# Independent verifier for INVARIANTIS + QFix experiment

import json
import re
import sys
import io


def execute_code(code):
    old_stdout = sys.stdout
    old_stdin = sys.stdin
    try:
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        sys.stdout = stdout_capture
        sys.stderr = stderr_capture
        namespace = {}
        exec(code, namespace)
        outcome = 'ok'
        result = ' executed without error'
    except Exception as e:
        outcome = 'exception'
        result = str(e)
        stdout_capture.write('')
        stderr_capture.write(str(e))
        exit_code = 1
    finally:
        sys.stdout = old_stdout
        sys.stdin = old_stdin
    return {
        'outcome': outcome,
        'stdout': stdout_capture.getvalue(),
        'stderr': stderr_capture.getvalue(),
        'result': result,
        'exit_code': exit_code,
        'evidence_trusted': True,
        'work_dir': '<temp>'
    }


def verify_repair(code, expected_output_pattern, baseline_error_type=None,
                  baseline_message_key=None):
    """
    Independent verification of a code repair.
    Unlike QFix, this verifier is independent - it doesn't depend on
    QFix's own success result. Uses INVARIANTIS oracle concepts:
    check final sandbox state against a trusted expected-output oracle.
    """
    exec_result = execute_code(code)

    criteria = {}
    reasons = []

    # C1: Baseline failure reproduced
    if baseline_error_type and exec_result['outcome'] == 'exception':
        exc_type = exec_result.get('exc_type', '')
        if baseline_message_key and baseline_message_key in exec_result.get('message', ''):
            c1_passed = True
            reasons.append('C1: Baseline ' + baseline_error_type + ' reproduced')
        else:
            c1_passed = False
            reasons.append('C1: Baseline ' + baseline_error_type + ' not reproduced')
    else:
        c1_passed = True
        reasons.append('C1: N/A (no baseline failure expected after repair)')

    criteria['C1'] = {'passed': c1_passed, 'detail': reasons[-1]}

    # C2: Corrected execution completed
    if exec_result['outcome'] == 'ok':
        c2_passed = True
        reasons.append('C2: Corrected execution completed successfully')
    else:
        c2_passed = False
        reasons.append('C2: Corrected execution did not complete')
    criteria['C2'] = {'passed': c2_passed, 'detail': reasons[-1]}

    # C3: Baseline failure signature not reproduced
    if c2_passed and baseline_error_type:
        collapsed_stdout = re.sub(r'\s+', ' ',
                                  exec_result.get('stdout', '') + ' ').strip()
        if baseline_message_key and baseline_message_key not in collapsed_stdout:
            c3_passed = True
            reasons.append(
                'C3: Baseline failure signature not reproduced (good - repair fixed it)')
        else:
            c3_passed = False
            reasons.append(
                'C3: Baseline failure signature still present (repair incomplete)')
    else:
        c3_passed = True
        reasons.append('C3: N/A')
    criteria['C3'] = {'passed': c3_passed, 'detail': reasons[-1]}

    # C4: Within execution limits
    if exec_result['outcome'] != 'limit':
        c4_passed = True
        reasons.append('C4: Within execution limits')
    else:
        c4_passed = False
        reasons.append('C4: Execution limits exceeded')
    criteria['C4'] = {'passed': c4_passed, 'detail': reasons[-1]}

    # C5: Expected observable result
    if expected_output_pattern:
        collapsed = re.sub(r'\s+', ' ',
                           exec_result.get('stdout', '') + ' ').strip()
        if re.search(expected_output_pattern, collapsed):
            c5_passed = True
            reasons.append('C5: Expected observable result found')
        else:
            c5_passed = False
            reasons.append(
                'C5: Expected output pattern not found')
    else:
        c5_passed = True
        reasons.append('C5: N/A')
    criteria['C5'] = {'passed': c5_passed, 'detail': reasons[-1]}

    all_passed = all(c['passed'] for c in criteria.values())
    if all_passed:
        verdict = 'VERIFIED'
    else:
        verdict = 'FAILED'

    return {
        'verdict': verdict,
        'criteria': criteria,
        'reasons': reasons,
        'exec_result': exec_result
    }


# Test the verifier
print('=== Independent Verifier Test ===')
print()

# 1. Baseline before defect injection (corrected code)
code_corrected = open(
    'C:/Users/SV/Downloads/Qfix/fixtures/disposable_test_expected.py').read()
print('1. Baseline (corrected code):')
result = verify_repair(code_corrected, expected_output_pattern=r'Average: 3\.0')
print('   Verdict: ' + result['verdict'])
print('   Criteria: ' + json.dumps(result['criteria'], indent=2))
print()

# 2. Defective fixture
code_defective = open(
    'C:/Users/SV/Downloads/Qfix/fixtures/disposable_test.py').read()
print('2. Defective fixture:')
result = verify_repair(code_defective, expected_output_pattern=r'Average: 3\.0',
                       baseline_error_type='NameError',
                       baseline_message_key="name 'suum' is not defined")
print('   Verdict: ' + result['verdict'])
print('   Criteria: ' + json.dumps(result['criteria'], indent=2))
print()

# 3. Negative control: intentionally incorrect repair
code_negative = '''def compute_average(numbers):
    total = sum(numbers) + "NOT_A_NUMBER"  # INTENTIONAL ERROR
    count = len(numbers)
    average = total / count
    return average
'''
print('3. Negative control (incorrect repair):')
result = verify_repair(code_negative, expected_output_pattern=r'Average: 3\.0',
                       baseline_error_type='TypeError',
                       baseline_message_key='could not concatenate')
print('   Verdict: ' + result['verdict'])
print('   Criteria: ' + json.dumps(result['criteria'], indent=2))
