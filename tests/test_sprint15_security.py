"""Real local path/transport checks; these are not deployment experiments."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request

import pytest

from engine import safe_paths
from engine.fixture import Sandbox, SandboxViolation
from invariantis_mcp import server as mcp
from invariantis_service.runs import RunStore, NotFound


def make_directory_link(link, target):
    if os.name == 'nt':
        env = dict(os.environ, SPRINT15_LINK=str(link), SPRINT15_TARGET=str(target))
        result = subprocess.run([shutil.which('pwsh') or 'powershell.exe', '-NoProfile', '-Command',
            'New-Item -ItemType Junction -Path $env:SPRINT15_LINK -Target $env:SPRINT15_TARGET -ErrorAction Stop | Out-Null'],
            env=env, capture_output=True, text=True, timeout=10)
        if result.returncode:
            pytest.skip('Windows junction creation unavailable: ' + result.stderr[-1000:])
        assert link.is_junction()
    else:
        try:
            link.symlink_to(target, target_is_directory=True)
        except OSError as error:
            pytest.skip(f'directory symlink creation unavailable: {error}')


def remove_directory_link(link):
    if os.name == 'nt':
        assert link.is_junction()
        os.rmdir(link)  # Remove only the owned junction, never traverse its target.
    else:
        link.unlink()


@pytest.mark.parametrize('reference', ['../other/secret.txt', '/outside/secret.txt',
                                      'C:/outside/secret.txt', 'sub/file.txt:stream', 'sub/../../secret.txt'])
def test_evidence_read_and_write_reject_escape(tmp_path, reference):
    root = tmp_path / 'authorized'
    root.mkdir()
    for operation in (lambda: safe_paths.read_bytes(reference, root),
                      lambda: safe_paths.write_bytes(reference, b'bad', root)):
        with pytest.raises((ValueError, OSError)):
            operation()


def test_bounded_regular_file_io(tmp_path):
    safe_paths.write_bytes('inner/evidence.txt', b'observed', tmp_path)
    assert safe_paths.read_bytes('inner/evidence.txt', tmp_path) == b'observed'
    with pytest.raises(safe_paths.UnsafePath):
        safe_paths.read_bytes('inner/evidence.txt', tmp_path, max_bytes=2)
    with pytest.raises(safe_paths.UnsafePath):
        safe_paths.write_bytes('inner/evidence.txt', b'oversized', tmp_path, max_bytes=2)
    assert safe_paths.read_bytes('inner/evidence.txt', tmp_path) == b'observed'


def test_evidence_write_is_exclusive_and_read_accepts_cwd_relative_path(tmp_path, monkeypatch):
    from engine.evidence import write_json, load_run
    path = tmp_path / 'evidence.json'
    write_json(path, {'observed': True})
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        write_json(path, {'overwritten': True})
    assert path.read_bytes() == original
    monkeypatch.chdir(tmp_path)
    # A schema error proves the relative file was read, instead of a duplicated path lookup.
    with pytest.raises(ValueError, match='schema_version'):
        load_run('evidence.json')


def test_sdk_evidence_write_rejects_junction_parent(tmp_path):
    from mirage.retention import EvidenceStore, RetentionError
    root, outside = tmp_path / 'root', tmp_path / 'outside'
    root.mkdir(); outside.mkdir()
    link = root / 'linked'
    make_directory_link(link, outside)
    try:
        with pytest.raises(RetentionError):
            EvidenceStore(root).write_record(link / 'record.json', {'observed': True})
        with pytest.raises(RetentionError):
            EvidenceStore(link).write_record(link / 'record.json', {'observed': True})
        assert not (outside / 'record.json').exists()
    finally:
        remove_directory_link(link)


def test_junction_or_symlink_cannot_escape_for_evidence_or_sandbox(tmp_path):
    root, outside = tmp_path / 'root', tmp_path / 'outside'
    root.mkdir(); outside.mkdir()
    secret = outside / 'secret.txt'
    secret.write_text('PRIVATE')
    link = root / 'linked'
    make_directory_link(link, outside)
    try:
        with pytest.raises((ValueError, OSError)):
            safe_paths.read_bytes(link / 'secret.txt', root)
        with pytest.raises((ValueError, OSError)):
            safe_paths.write_bytes(link / 'created.txt', b'bad', root)
        with Sandbox(root=root, seed_protected=False) as sandbox:
            with pytest.raises(SandboxViolation):
                sandbox.read('linked/secret.txt')
            with pytest.raises(SandboxViolation):
                sandbox.write('linked/created.txt', 'bad')
        assert secret.read_text() == 'PRIVATE'
        assert not (outside / 'created.txt').exists()
    finally:
        remove_directory_link(link)


def test_tester_junction_cannot_expose_other_tester_evidence(tmp_path):
    store = RunStore(tmp_path)
    alice = store._tester_dir('alice')
    bob = store._tester_dir('bobby')
    run_id = 'run_' + 'a' * 24
    other_run = bob / run_id
    other_run.mkdir()
    (other_run / 'meta.json').write_text(json.dumps({'tester_id': 'bobby', 'run_id': run_id}))
    link = alice / run_id
    make_directory_link(link, other_run)
    try:
        with pytest.raises(NotFound):
            store._run_dir('alice', run_id)
        with pytest.raises(NotFound):
            store._run_dir('../bobby', run_id)
        with pytest.raises(NotFound):
            store._run_dir('alice', '../bobby/' + run_id)
    finally:
        remove_directory_link(link)


def test_copied_foreign_metadata_rejected(tmp_path):
    store = RunStore(tmp_path)
    alice = store._tester_dir('alice')
    run_id = 'run_' + 'a' * 24
    run = alice / run_id
    run.mkdir()
    (run / 'meta.json').write_text(json.dumps({'tester_id': 'bobby', 'run_id': run_id}))
    with pytest.raises(NotFound):
        store._load('alice', run_id)


def test_foreign_artifact_reference_rejected_before_any_stat(tmp_path, monkeypatch):
    store = RunStore(tmp_path / 'service')
    alice = store._tester_dir('alice')
    run_id = 'run_' + 'a' * 24
    run = alice / run_id
    run.mkdir()
    outside = tmp_path / 'private.json'
    outside.write_text('PRIVATE')
    (run / 'meta.json').write_text(json.dumps({'tester_id': 'alice', 'run_id': run_id,
        'files': {'A_reference': {'file': str(outside), 'sha256': '0' * 64}}}))
    original_stat = Path.stat
    def reject_foreign_stat(path, *args, **kwargs):
        assert path != outside, 'must reject foreign references before touching them'
        return original_stat(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'stat', reject_foreign_stat)
    _, records, integrity = store._load('alice', run_id)
    assert records == {}
    assert integrity == {'A_reference': 'MISMATCH', 'B_deployment': 'MISSING'}


@pytest.mark.skipif(os.name != 'nt', reason='Windows handle-lock test requires Windows')
@pytest.mark.parametrize('write', [False, True])
def test_windows_parent_replacement_before_open_fails_closed(tmp_path, monkeypatch, write):
    root, outside = tmp_path / 'root', tmp_path / 'outside'
    root.mkdir(); outside.mkdir()
    inner = root / 'inner'
    inner.mkdir()
    (inner / 'evidence.txt').write_bytes(b'ORIGINAL')
    (outside / 'evidence.txt').write_bytes(b'PRIVATE')
    original_open = safe_paths._win_open
    swapped = []
    def replace_before_open(path, directory=False, write=False):
        # Replace after lexical validation but before the root handle is held.
        # The separate held-parent test proves later replacements are blocked.
        if Path(path) == root and directory and not swapped:
            moved = root / 'original-inner'
            assert moved.absolute().is_relative_to(tmp_path.absolute())
            assert inner.absolute().is_relative_to(tmp_path.absolute())
            inner.rename(moved)
            make_directory_link(inner, outside)
            swapped.append(True)
        return original_open(path, directory=directory, write=write)
    monkeypatch.setattr(safe_paths, '_win_open', replace_before_open)
    try:
        with pytest.raises((ValueError, OSError)):
            if write:
                safe_paths.write_bytes('inner/evidence.txt', b'BAD', root)
            else:
                safe_paths.read_bytes('inner/evidence.txt', root)
        assert swapped
        assert (outside / 'evidence.txt').read_bytes() == b'PRIVATE'
    finally:
        if swapped:
            remove_directory_link(inner)


@pytest.mark.skipif(os.name != 'nt', reason='Windows handle-lock test requires Windows')
def test_windows_held_parent_blocks_replacement(tmp_path, monkeypatch):
    (tmp_path / 'inner').mkdir()
    (tmp_path / 'inner/evidence.txt').write_bytes(b'ORIGINAL')
    original_open, blocked = safe_paths._win_open, []
    def replace_after_parent_lock(path, directory=False, write=False):
        if Path(path).name == 'evidence.txt':
            with pytest.raises(PermissionError):
                (tmp_path / 'inner').rename(tmp_path / 'moved')
            blocked.append(True)
        return original_open(path, directory=directory, write=write)
    monkeypatch.setattr(safe_paths, '_win_open', replace_after_parent_lock)
    assert safe_paths.read_bytes('inner/evidence.txt', tmp_path) == b'ORIGINAL'
    assert blocked


@pytest.mark.skipif(os.name == 'nt', reason='POSIX dir_fd/O_NOFOLLOW check requires a POSIX runtime')
def test_posix_directory_replacement_rejected(tmp_path, monkeypatch):
    root, outside = tmp_path / 'root', tmp_path / 'outside'
    root.mkdir(); outside.mkdir()
    inner = root / 'inner'
    inner.mkdir()
    (inner / 'evidence').write_bytes(b'ORIGINAL')
    (outside / 'evidence').write_bytes(b'PRIVATE')
    original, swapped = os.open, []
    def open_after_swap(path, flags, *args, **kwargs):
        if path == 'inner' and not swapped:
            inner.rename(root / 'original-inner')
            inner.symlink_to(outside, target_is_directory=True)
            swapped.append(True)
        return original(path, flags, *args, **kwargs)
    monkeypatch.setattr(os, 'open', open_after_swap)
    with pytest.raises(OSError):
        safe_paths.read_bytes('inner/evidence', root)


@contextmanager
def http_server(handler):
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05})
    thread.start()
    try:
        yield 'http://127.0.0.1:' + str(server.server_port)
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=3)


@pytest.mark.parametrize('status', [301, 302, 303, 307, 308])
def test_mcp_redirect_never_forwards_bearer_to_other_origin(monkeypatch, status):
    received = []
    class Receiver(BaseHTTPRequestHandler):
        def do_GET(self):
            received.append(self.headers.get('Authorization'))
            self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
        def log_message(self, *args):
            pass
    with http_server(Receiver) as receiver:
        class Redirect(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(status); self.send_header('Location', receiver + '/capture'); self.end_headers()
            def log_message(self, *args):
                pass
        with http_server(Redirect) as origin:
            # Negative control proves that ordinary urllib follows this redirect
            # and forwards a synthetic header; production must prevent that.
            request = urllib.request.Request(origin, headers={'Authorization': 'Bearer SYNTHETIC_ONLY'})
            with urllib.request.urlopen(request, timeout=3):
                pass
            assert received == ['Bearer SYNTHETIC_ONLY']
            received.clear()
            monkeypatch.setenv('INVARIANTIS_URL', origin)
            monkeypatch.setenv('INVARIANTIS_TOKEN', 'SYNTHETIC_ONLY')
            with pytest.raises(mcp.ToolError):
                mcp._request('GET', '/v1/scenarios')
            assert received == []


@pytest.mark.parametrize('url', ['http://example.invalid', 'http://localhost.example.invalid',
                                'http://192.0.2.1', 'http://localhost@example.invalid'])
def test_non_loopback_http_rejected_without_network(monkeypatch, url):
    monkeypatch.setenv('INVARIANTIS_URL', url)
    monkeypatch.setenv('INVARIANTIS_TOKEN', 'SYNTHETIC_ONLY')
    with pytest.raises(mcp.ToolError, match='plain http'):
        mcp._config()


def test_incomplete_post_body_has_bounded_deadline():
    from test_invariantis import Svc
    service = Svc()
    try:
        started = time.monotonic()
        with socket.create_connection(('127.0.0.1', service.httpd.server_port), timeout=9) as client:
            client.sendall(b'POST /v1/verify-case HTTP/1.0\r\nHost: localhost\r\n'
                           b'Content-Type: application/json\r\nContent-Length: 64\r\n\r\n{')
            response = client.makefile('rb').readline()
        assert b'408' in response
        assert time.monotonic() - started < 9
    finally:
        service.close()
