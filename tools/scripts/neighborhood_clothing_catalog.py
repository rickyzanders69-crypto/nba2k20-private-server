"""Build private Swags test content from reviewed, installed clothing metadata.

No game definitions are bundled. Product IDs are stable server SKUs, not claims
about the original online catalog. The native STREET tag also occurs on the
installed fallback's casual clothing. Outputs still require native validation.
"""
import copy
import zlib


def extend_neighborhood_tops(catalog, layout, definitions, selected_names):
    if not isinstance(selected_names,list) or not 1<=len(selected_names)<=32 or len(set(selected_names))!=len(selected_names):
        raise ValueError('select unique reviewed clothing names')
    lookup={item['cname']:item for item in definitions}
    result=copy.deepcopy(catalog);directory=copy.deepcopy(layout)
    ids={item['item_id'] for item in result};names={item['cname'] for item in result}
    category='STORE_CATEGORY:SERVER_TOPS'
    original_category=zlib.crc32(layout['SWAGS'][0][0][0]['tag'].encode())
    template=next((item for item in catalog if lookup.get(item['cname'],{}).get('slot_crc')==zlib.crc32(b'TOP')
                   and original_category in item.get('tag_crcs',[])),None)
    if template is None:raise ValueError('reviewed native top tag template required')
    # Retain the installed top's native eligibility/slot tags. A minimal tag
    # list parsed but produced an empty, locked native directory in live testing.
    tags=[tag for tag in template['tag_crcs'] if tag!=original_category]
    tags=list(dict.fromkeys(tags+[zlib.crc32(tag.encode()) for tag in
        ('TYPE:STORE','PAGE:TKWORLD_PARK_CLOTHING_STORE','PAGE:CLOSET_PARK_CLOTHING','LOOK_CATEGORY:STREET',category)]))
    for name in selected_names:
        if not isinstance(name,str) or not 1<=len(name)<=127 or not all(c.isascii() and (c.isalnum() or c=='_') for c in name):
            raise ValueError('invalid clothing name')
        definition=lookup.get(name)
        if (definition is None or definition['name_crc']!=zlib.crc32(name.encode())
                or definition['slot_crc']!=zlib.crc32(b'TOP')):
            raise ValueError('unverified top definition')
        identity=zlib.crc32(('private-server:clothing:'+name).encode())
        if not identity or identity in ids or name in names:raise ValueError('clothing catalog collision')
        ids.add(identity);names.add(name)
        result.append({'_item_id':identity,'item_id':identity,'_type':'STORE','price':0,
                       'cname':name,'tag_crcs':tags[:]})
    cell=copy.deepcopy(directory['SWAGS'][0][0][0])
    cell.update(title='NEIGHBORHOOD',store_type='SWAG_PREMIUM_SHIRTS',tag=category,
                description='Regular clothing')
    directory['SWAGS'].insert(0,[[cell]])
    directory['version']+=1
    return result,directory
