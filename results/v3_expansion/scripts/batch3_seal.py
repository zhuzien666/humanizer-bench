"""Close the reporting-log race without altering any scientific evidence."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expansion_common import ROOT, OUT, provenance, read_json, ref, sha
from batch3_runtime import atomic_json


def main():
    manifest_path = OUT / 'verification/batch3_artifact_manifest.json'
    acceptance_path = OUT / 'batch3_completion_summary.json'
    manifest, acceptance = read_json(manifest_path), read_json(acceptance_path)
    differences = [r for r in manifest['files'] if sha(ROOT / r['path']) != r['sha256']]
    expected = 'results/v3_expansion/verification/batch3_handoff.log'
    if [r['path'] for r in differences] != [expected]:
        raise ValueError('Only the reporting process’s own final stdout line may need sealing')
    # The reporter hashed its active log before printing its final status. Save
    # both original unsealed receipts and change only report-level hashes.
    archive = OUT / 'verification/batch3_unsealed_report_receipts'
    archive.mkdir(exist_ok=False)
    old_manifest = archive / 'artifact_manifest_before_log_close.json'
    old_acceptance = archive / 'completion_receipt_before_log_close.json'
    old_manifest.write_bytes(manifest_path.read_bytes())
    old_acceptance.write_bytes(acceptance_path.read_bytes())
    receipt_path = OUT / 'verification/batch3_log_sealing.json'
    atomic_json(receipt_path, {**provenance('post_report_log_closed_hash_sealing'), 'status': 'passed',
                'reason': 'Reporter emitted its completion line after hashing its own redirected stdout. All scientific data hashes already match; close the log before sealing its final hash.',
                'changed_file': expected, 'before_sha256': differences[0]['sha256'],
                'after_sha256': sha(ROOT / expected), 'scientific_output_changes': [],
                'original_unsealed_manifest': ref(old_manifest), 'original_unsealed_completion_receipt': ref(old_acceptance)})
    manifest['files'] = [ref(ROOT / r['path']) if r['path'] == expected else r for r in manifest['files']]
    manifest['files'] += [ref(p) for p in (old_manifest, old_acceptance, receipt_path, Path(__file__).resolve())]
    manifest['status'] = 'passed_after_reporting_log_closed'
    manifest['log_sealing_receipt'] = ref(receipt_path)
    atomic_json(manifest_path, manifest, exclusive=False)
    acceptance['artifact_manifest'] = ref(manifest_path)
    acceptance['log_sealing_receipt'] = ref(receipt_path)
    acceptance['integrity_and_sanitization'] = 'passed_after_reporting_log_closed'
    atomic_json(acceptance_path, acceptance, exclusive=False)
    assert all(sha(ROOT / item['path']) == item['sha256'] for item in manifest['files'])
    assert ref(manifest_path) == read_json(acceptance_path)['artifact_manifest']
    print('All sealed artifact hashes match; no scientific output, prior archive, registration or figure changed.')


if __name__ == '__main__':
    main()
