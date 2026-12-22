"""Small typed relationships shared by quest, item and map cards."""
import math

from .reference_recipes import crafting_routes


def relationship(store,kind,identity,subtitle='',*,key=None):
    record=store.entry(kind,identity)
    if not record:return None
    entry,row=record
    return dict(key=key or entry.key,target=entry.key if store.available(kind,identity) else None,
                name=entry.name,subtitle=subtitle,icon=entry.icon)


def quest_rewards(row):
    """Keep choice/class pools separate; never count their flat copies twice."""
    result=[]
    for index,reward in enumerate(row.get('rewards',[])):
        if reward.get('type')=='item' and reward.get('guaranteed') is False:continue
        result.append({**reward,'key':('reward',index),'caption':'Reward'})
    for field,label in (('reward_choices','Choose one'),('reward_random','Random reward')):
        for pool_index,pool in enumerate(row.get(field,[])):
            for group_index,group in enumerate(pool.get('groups',[])):
                items=group.get('items',[]);weights=[r.get('weight') for r in items]
                valid=bool(items and all(type(n) in (int,float) and math.isfinite(n) and n>0 for n in weights))
                total=sum(weights) if valid else 0
                for index,item in enumerate(items):
                    caption=label
                    if field=='reward_random' and total:caption+=' · '+f"{100*item['weight']/total:.1f}".rstrip('0').rstrip('.')+'%'
                    classes=group.get('classes') or []
                    if classes:caption+=' · '+', '.join(classes)
                    result.append(dict(type='item',**item,key=(field,pool_index,group_index,index),caption=caption))
    return result


def quest_start_items(row):
    return [dict(item, key=('start-item', index), caption='Given at start')
            for index, item in enumerate(row.get('start_items', []))
            if item.get('type') == 'item' and type(item.get('id')) is int
            and type(item.get('count')) is int and item['count'] > 0]


def item_quest_sources(store,item_id):
    records = []
    for entry, row in store.quests_for(item_id):
        grants = (*quest_start_items(row), *quest_rewards(row))
        variants = {grant['caption'] for grant in grants if grant.get('type') == 'item' and grant.get('id') == item_id}
        if not variants:
            continue
        labels = ['Quest']
        if entry.level:
            labels.append(f'Lv. {entry.level}')
        if 'Given at start' in variants:
            labels.append('Given at start')
        elif len(variants) == 1 and 'Reward' not in variants:
            labels.append(next(iter(variants)).replace('Random reward · ', '').replace('Choose one', 'Choice reward'))
        caption = ' · '.join(labels)
        records.append(dict(key=('quest', entry.id), target=entry.key, name=entry.name,
                            subtitle=caption, icon=entry.icon, tip=entry.name+'\n'+caption))
    return records


def item_crafting_sources(store,entry,row):
    records=[]
    for recipe,base,ingredients,catalyst in crafting_routes(store,entry,row):
        title=f"Crafting · {recipe['discipline']} rank {recipe['req_skill_level']}"
        summary='Catalyst chance' if catalyst else f"Makes {recipe['output_count']:,}"
        if recipe['meso_cost']:summary+=f" · Fee {recipe['meso_cost']:,} mesos"
        materials=[f'{count:,} × {part.name}' for part,count in ingredients]
        if catalyst:materials.append(catalyst.name)
        notes=[title,summary]
        if catalyst:notes.append(f'Use the catalyst with the recipe for {base.name}.')
        records.append(dict(key=('recipe',recipe['id'],bool(catalyst)),target=base.key if catalyst else None,
                            name=title,subtitle=summary,detail=' · '.join(materials),icon=ingredients[0][0].icon,
                            tip='\n'.join([*notes,*materials,'Source: OSMS Data Explorer'])))
    return records


def quest_order(entries, details):
    """Order only explicit edges within one result set. Never infer links from titles."""
    from graphlib import TopologicalSorter, CycleError
    by_id = {entry.id:entry for entry in entries}
    graph = TopologicalSorter()
    for identity in by_id:
        graph.add(identity)
    for identity, (_, row) in details.items():
        for requirement in row.get('requirements', []):
            other = requirement.get('id')
            if (requirement.get('type')=='quest' and requirement.get('state')==2
                    and type(other) is int and other in by_id and other != identity):
                graph.add(identity, other)
        following = row.get('next_quest_id')
        if type(following) is int and following in by_id and following != identity:
            graph.add(following, identity)
    try:
        return [by_id[key] for key in graph.static_order()]
    except CycleError:
        # Some repeatable quests have circular links. Keep the normal level order.
        return entries
