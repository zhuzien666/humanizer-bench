"""Read-only audit of all seven source tasks. Never opens detector score files."""
from collections import Counter, defaultdict
import csv
from difflib import SequenceMatcher
import io
from pathlib import Path
import re
import subprocess
import time
import zipfile
from expansion_common import OUT, SOURCE, SOURCE_REVISION, provenance, ref, sha_bytes, write_json

TASKS = {
    'Does the electoral college work?': ('23337', 'FL1_does_the_electoral_college_work', 'existing_development', 'Native text PDF; existing accepted source.'),
    'Car-free cities': ('23349', 'FL2_car-free_cities', 'existing_test', 'Native text PDF; existing accepted source.'),
    'Driverless cars': ('IN2_driverless_cars', 'IN2_driverless_cars', 'eligible_text_candidate', 'Complete article is prose, no chart, photograph or diagram; later pages are planning/checklist/task.'),
    'Exploring Venus': ('IN3_exploring_venus', 'IN3_exploring_venus', 'recommended_second_test', 'Complete article is prose, no chart, photograph or diagram. Distinct science topic; evaluates evidence rather than explaining car policy.'),
    '"A Cowboy Who Rode the Waves"': ('IN5_a_cowboy_who_rode_the_waves', 'IN5_a_cowboy_who_rode_the_waves', 'eligible_text_candidate', 'Single-page prose article and writing task; no chart, photograph or diagram. Grade6 differs from existing grade10 task.'),
    'Facial action coding system': ('IN1_facial_action_coding_system', 'IN1_facial_action_coding_system', 'excluded_visual_material', 'Mona Lisa image appears in the supplied article; not certified equal-modality text-only input.'),
    'The Face on Mars': ('IN6_the_face_on_mars', 'IN6_the_face_on_mars', 'excluded_visual_material', 'Multiple Mars photographs compare visual appearances, directly relevant to the argument.'),
}


def source_rows():
    path = SOURCE / 'asap2_ASAP_2_Final_github_train.zip'
    with zipfile.ZipFile(path) as archive:
        member = 'ASAP_2_Final_github_train.csv'
        content = archive.read(member)
    return list(csv.DictReader(io.StringIO(content.decode('utf-8-sig')))), member, sha_bytes(content)


def eligible_rows(rows):
    result, rejected, seen = [], Counter(), set()
    for r in sorted(rows, key=lambda r: r['essay_id']):
        digest = sha_bytes(r['full_text'].encode())
        reason = ('missing_assignment' if r['assignment'].strip().lower() in ('', 'na', 'nan')
                  else 'anonymization_marker' if 'PROPER_NAME' in r['full_text']
                  else 'blank' if not r['full_text'].strip()
                  else 'duplicate_text' if digest in seen else None)
        if reason:
            rejected[reason] += 1
        else:
            seen.add(digest)
            result.append(r)
    return result, dict(rejected)


def main():
    clock = time.perf_counter()
    rows, member, member_sha = source_rows()
    groups = defaultdict(list)
    for row in rows:
        groups[row['prompt_name']].append(row)
    if set(groups) != set(TASKS):
        raise ValueError('Unexpected task inventory; stop instead of dropping tasks')
    tasks = []
    for name, (identifier, stem, status, note) in TASKS.items():
        group = groups[name]
        eligible, rejected = eligible_rows(group)
        assignments = sorted({r['assignment'] for r in group if r['assignment'].strip().lower() not in ('', 'na', 'nan')})
        pdf = SOURCE / 'source_materials' / (stem + '.pdf')
        images = subprocess.check_output(['pdfimages', '-list', str(pdf)], text=True)
        task = {'task_id': 'asap2:' + identifier, 'prompt_name': name, 'status': status,
                'publisher_numeric_task_id': identifier if identifier.isdigit() else None,
                'id_scope': 'Existing FL numeric task ID, otherwise stable source-PDF stem; no invented233xx identifier.',
                'source_rows': len(group), 'eligible_human_n': len(eligible), 'enough_for_n60': len(eligible) >= 60,
                'rejected': rejected, 'grade_levels': dict(Counter(r['grade_level'] for r in group)),
                'assignment_variants': [{'text': text, 'sha256': sha_bytes(text.encode())} for text in assignments],
                'source_pdf': ref(pdf), 'pdf_image_inventory': images.splitlines(),
                'visual_modality_review': note,
                'important_limitation': 'PDF raster object counts do not distinguish a scanned text page from an informative picture. Eligibility is based on inspected page content, not presence/absence of raster objects.'}
        review = SOURCE / 'source_materials' / (stem + '_ocr300')
        task['review_page_images'] = [ref(p) for p in sorted(review.glob('page-*.png'))]
        tasks.append(task)
    report = {**provenance('all_task_text_modality_and_human_pool_audit'), 'status': 'completed',
              'actual_corpus_size': len(rows), 'models': [], 'detectors': [], 'attacks': [],
              'source_zip': ref(SOURCE / 'asap2_ASAP_2_Final_github_train.zip'),
              'csv_member': member, 'csv_member_sha256': member_sha,
              'source_material_zip': ref(SOURCE / 'asap2_ASAP_2_source_texts.zip'), 'tasks': tasks,
              'recommended_task_id': 'asap2:IN3_exploring_venus',
              'recommendation_basis': 'No visual information required, ample human pool, different topic from both existing tasks, and grade10 cohort. No detector scores or sample quality ratings used.',
              'transcription_policy': 'Scanned IN prose requires a separately frozen, visually corrected transcript. Old OCR is retained unchanged and is not silently promoted as exact source.',
              'human_filter': 'Original task/assignment available, nonblank text, no publisher PROPER_NAME marker, exact-text deduplication. No grade/length/quality/detector-score filter.',
              'wall_clock_seconds': time.perf_counter() - clock}
    write_json(OUT / 'preflight/task_candidates.json', report)
    print([(t['task_id'], t['eligible_human_n'], t['status']) for t in tasks])


if __name__ == '__main__':
    main()
