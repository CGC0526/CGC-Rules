"""Validate an explicit owner approval without logging the supplied text."""
import os
import re


def approve(actor, trigger, ref, sha, raw):
    if actor != 'CGC0526' or trigger != 'CGC0526':
        raise ValueError('Only CGC0526 may dispatch or retry a release.')
    if ref != 'refs/heads/main':
        raise ValueError('Select the main branch, not a tag or another branch.')
    value = raw.strip().lower()
    if not value:
        raise ValueError('Missing reviewed_source. Start a new run with the approved full commit SHA.')
    if not re.fullmatch('[0-9a-f]{40}', value):
        raise ValueError('Invalid reviewed_source. Enter only 40 hexadecimal characters.')
    if value != sha:
        raise ValueError('Approval does not match this run. Review the current main commit before a new dispatch.')
    return value


if __name__ == '__main__':
    env = os.environ
    try:
        approved = approve(env['GITHUB_ACTOR'], env['REVIEW_TRIGGER'],
                           env['GITHUB_REF'], env['GITHUB_SHA'], env.get('REVIEW_INPUT', ''))
    except ValueError as error:
        print(f'::error title=Release approval rejected::{error}')
        raise SystemExit(1)
    with open(env['GITHUB_OUTPUT'], 'a') as output:
        print('sha=' + approved, file=output)
    print('Approved main commit', approved)
