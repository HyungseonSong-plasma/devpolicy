"""Resolve additive project profiles. Policies are trusted, version-pinned data, not code."""
from copy import deepcopy
from .quality_specification import validate_policy, keyed, need, positive, string, fingerprint

def resolve(common, profile, inventory):
    common, profile = deepcopy(common), deepcopy(profile)
    need(common.get('schema_version') == profile.get('schema_version') == '1.0', 'Unsupported schema')
    need(string(common.get('id')) and string(profile.get('id')) and positive(common.get('version')) and positive(profile.get('version')), 'Invalid policy/profile identity')
    need(profile.get('extends') == {'id': common['id'], 'version': common['version']}, 'Stale common policy reference')
    base = keyed(common['criteria'], 'id')
    extras = keyed(profile['criteria'], 'id')
    bindings = keyed(profile['bindings'], 'id')
    need(not set(base) & set(extras), 'Profile shadows common criterion')
    need(set(bindings) == set(base), 'Missing or unknown common criterion binding')
    domains = keyed(common['domains'], 'id')
    added_domains = keyed(profile['domains'], 'id')
    need(not set(domains) & set(added_domains), 'Profile shadows common domain')
    result = []
    for k, c in base.items():
        b = bindings[k]
        need(set(b) <= {'id','inspector','readiness','legacy_acceptance'} and {'id','inspector','readiness'} <= set(b), 'Binding overrides common criterion or is incomplete')
        need('inspector' not in c and 'readiness' not in c, 'Common policy contains execution binding')
        need(c.get('required') is True, 'Common mandatory criterion weakened')
        row = dict(c, inspector=b['inspector'], readiness=b['readiness'])
        if 'legacy_acceptance' in b:
            need(string(b['legacy_acceptance']), 'Invalid project-specific acceptance')
            row['acceptance'] += ' Additional project requirement: ' + b['legacy_acceptance']
        result.append(row)
    result.extend(extras.values())
    policy = {k: deepcopy(common[k]) for k in ('schema_version','gates','modes','statuses','failure_patterns','principles')}
    policy.update(id=profile['id']+'-RESOLVED', version=profile['version'],
        domains=sorted([*domains.values(),*added_domains.values()],key=lambda x:x['id']),
        criteria=sorted(result,key=lambda x:x['id']),
        scope='Candidate; not accepted. Common and profile fingerprints: '+fingerprint(common)+' '+fingerprint(profile))
    validate_policy(policy, inventory)
    return policy

def plan_all(policy, revision, scope):
    need(string(revision) and string(scope), 'Revision and scope required')
    return {'schema_version':'1.0','revision':revision,'scope':scope,'policy_sha256':fingerprint(policy),
        'decisions':[{'criterion_id':c['id'],'criterion_version':c['version'],'applicability':'APPLICABLE',
        'reason':'Default conservative scope; no independent exemption','approval_ref':None} for c in policy['criteria']]}

def legacy_reconstruction(common, profile, inventory):
    """Migration comparison only, never use legacy wording as effective policy."""
    policy = resolve(common, profile, inventory)
    old = profile['legacy']
    policy.update(id=old['id'],version=old['version'],scope=old['scope'])
    bindings = keyed(profile['bindings'], 'id')
    for row in policy['criteria']:
        if 'legacy_acceptance' in bindings.get(row['id'],{}):
            row['acceptance'] = bindings[row['id']]['legacy_acceptance']
    return policy
