"""Check a rendered external report without checkout writes."""
from pathlib import Path
import hashlib
import json
import re
import sys
root=Path(__file__).parent;version=sys.argv[1]
text=(root/('first-experiment-report.'+version+'.md')).read_text()
data=json.loads((root/('first-experiment-report.'+version+'.json')).read_bytes())
members=json.loads((root/('members.'+version+'.json')).read_bytes())
missing=[];bad=[];expected=None
for i,line in enumerate(text.splitlines(),1):
    if line.startswith('| '):
        count=len(re.split(r'(?<!\\)\|',line))
        if expected is None:expected=count
        elif count!=expected:bad.append({'line':i,'actual':count,'expected':expected})
    else:expected=None
for target in re.findall(r'\]\(([^)]+)\)',text):
    path=Path(target) if target.startswith('/') else root/target
    if not path.exists():missing.append(str(path))
repo=Path('/Users/agrudin/dev/my/ariadna')
checks={'schema':'ariadna-e47-first-experiment-report-review-v1','all_links_exist':not missing,'missing':missing,'all_table_columns_match':not bad,'bad_table_rows':bad,'all_members_match':all(hashlib.sha256(Path(m['path']).read_bytes()).hexdigest()==m['sha256'] for m in members['files']),'all_current_sources_match':all(hashlib.sha256((repo/p).read_bytes()).hexdigest()==pin for p,pin in data['measured_dirtytree_production_sources'].items()),'comparison_rows':len(data['comparison_16']),'broyden_columns':len(data['measured_broyden_columns']),'study_radii':len(data['first_study']),'native_profiles':len(data['native_profiles']),'source_count':len(data['measured_dirtytree_production_sources']),'make_state':data['full_make']['state'],'physical_validation':data['physical_validation'],'retained_execution_authorized':data['retained_execution_authorized']}
with (root/('review.'+version+'.json')).open('x') as stream:json.dump(checks,stream,sort_keys=True,indent=2);stream.write('\n')
assert all(checks[k] for k in ('all_links_exist','all_table_columns_match','all_members_match','all_current_sources_match'))
print(json.dumps(checks,sort_keys=True))
