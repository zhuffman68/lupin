"""Preserve the provenance of a relationship without adding votes or averaging rates."""

COLORS = {'Confirmed':'#8bdbb4', 'Observed':'#86baf5', 'Reported':'#eac784',
          'Disputed':'#f39d84', 'Historical':'#adb7c8'}


def _rank(row):
    # An actual sample supplies its own numerator and denominator. The most
    # recent one wins. Equivalent copies prefer the Wiki's interval fields.
    return (row.get('rate') is not None, row.get('date') or '',
            row.get('source')=='wiki', row.get('evidence')=='official',
            row.get('evidence')=='firsthand', not row.get('disputed'),
            row.get('source')=='meow',row.get('source')=='drop-pack')


def combine(reports):
    """One row per exact pair. Keep all distinct citations, including conflicts."""
    groups={}
    for report in reports:
        key=(report['monster_id'], report['item_id'], report['category'] if report['item_id'] is None else '')
        group=groups.setdefault(key,[])
        if report not in group:
            group.append(report)
    for group in groups.values():
        primary=max(group,key=_rank)
        result=dict(primary)
        if len(group)>1:
            result['supporting']=[r for r in group if r is not primary]
        if primary['source']!='meow' and any(r['source']=='meow' for r in group):
            result['also_reported']=True
        if any(r.get('quest') for r in group):
            result['quest']=True
        yield result


def reports(row):
    yield row
    yield from row.get('supporting',())


def quality(row, today):
    claims=list(reports(row))
    if any(r.get('event_ends_on','9999-12-31')<today for r in claims):
        return 'Historical'
    if any(r.get('evidence')=='official' for r in claims):
        return 'Confirmed'
    if any(r.get('disputed') for r in claims):
        return 'Disputed'
    if row.get('rate') is not None or any(r.get('evidence')=='firsthand' for r in claims):
        return 'Observed'
    return 'Reported'


def citation(report):
    source=report['source']
    name=report.get('source_name') or ('NiaMeowDB' if source=='meow' else 'MapleClassic Wiki')
    lines=[name]
    if report.get('context'):lines.append(report['context'])
    if report.get('checked_on'):lines.append('Source checked '+report['checked_on'])
    if report.get('date'):lines.append('Observed '+report['date'])
    if report.get('version'):lines.append('Game version '+report['version'])
    if report.get('build'):lines.append('Build '+report['build'])
    if report.get('rate') is not None:
        label=f"{report['rate']:.2f}% observed"
        if report.get('observed') is not None and report.get('kills'):
            label+=f" · {report['observed']:,} / {report['kills']:,} kills"
        lines.append(label)
    if report.get('low') is not None and report.get('high') is not None:
        lines.append(f"Reported interval {report['low']:g}–{report['high']:g}%")
    if source=='meow':
        lines.append(f"Votes · {report.get('upvotes',0):g} for / {report.get('downvotes',0):g} against")
    if report.get('disputed'):lines.append('Disputed report')
    if report.get('event_ends_on'):lines.append('Event end · '+report['event_ends_on'])
    if report.get('source_url'):lines.append(report['source_url'])
    return '\n'.join(lines)


def describe(row,today):
    grade=quality(row,today)
    if grade=='Historical':label='Past event drop'
    elif grade=='Disputed':label='Disputed report'
    elif row.get('event_ends_on'):label='Event drop'
    elif row.get('rate') is not None:
        label=f"{row['rate']:.2f}% observed"
        if row.get('date'):label+=' · '+str(row['date'])[:7]
    elif grade=='Confirmed':label='Official notice'
    elif grade=='Observed':label='Player observed'
    else:label='Reported'
    tip=[grade]
    if row.get('rate') is not None:
        tip.append('Sample from the recorded period. Current odds can differ.')
    if row.get('quest'):tip.append('Quest drop')
    # Two mirrors or two lookup directions are not independent reports.
    sources=list(dict.fromkeys(citation(r) for r in reports(row)))
    return grade,label,'\n'.join(tip)+'\n\n'+'\n\n'.join(sources)
