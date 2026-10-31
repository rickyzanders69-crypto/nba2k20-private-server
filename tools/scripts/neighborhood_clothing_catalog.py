"""Build private Swags test content from reviewed, installed clothing metadata.

No game definitions are bundled. Product IDs must resolve in the installed
product registry as well as the clothing registry. The native STREET tag occurs on the
installed fallback's casual clothing. Outputs still require native validation.
"""
import copy
import zlib


def extend_neighborhood_tops(catalog, layout, definitions, selected_names, products, *,
                             category='STORE_CATEGORY:SERVER_TOPS', title='NEIGHBORHOOD'):
    return extend_neighborhood_clothing(catalog,layout,definitions,selected_names,products,
                                       slot='TOP',category=category,title=title)


def extend_neighborhood_clothing(catalog, layout, definitions, selected_names, products, *,
                                 slot, category, title):
    store_types={'TOP':'SWAG_PREMIUM_SHIRTS','BOTTOMS':'SWAG_PANTS_AND_SHORTS',
                 'SHOES':'SWAG_2KCOLLECTION'}
    if slot not in store_types:
        raise ValueError('reviewed clothing slot template required')
    if not isinstance(selected_names,list) or not 1<=len(selected_names)<=32 or len(set(selected_names))!=len(selected_names):
        raise ValueError('select unique reviewed clothing names')
    lookup={item['cname']:item for item in definitions}
    result=copy.deepcopy(catalog);directory=copy.deepcopy(layout)
    ids={item['item_id'] for item in result};names={item['cname'] for item in result}
    if (not isinstance(category,str) or not category.startswith('STORE_CATEGORY:')
            or not category[15:] or len(category)>63
            or not all(c.isascii() and (c.isalnum() or c in '_:') for c in category)):
        raise ValueError('invalid clothing category')
    if not isinstance(title,str) or not 1<=len(title)<=63 or not title.isascii():
        raise ValueError('invalid clothing category title')
    if any(cell.get('tag')==category for page in directory['SWAGS'] for row in page for cell in row):
        raise ValueError('clothing category already exists')
    template=None;source_cell=None
    for page in layout['SWAGS']:
        for row in page:
            for cell in row:
                source_tag=zlib.crc32(cell['tag'].encode())
                template=next((item for item in catalog
                    if lookup.get(item['cname'],{}).get('slot_crc')==zlib.crc32(slot.encode())
                    and source_tag in item.get('tag_crcs',[])),None)
                if template is not None:
                    source_cell=cell;break
            if template is not None:break
        if template is not None:break
    if template is None:raise ValueError('reviewed native slot tag template required')
    original_category=zlib.crc32(source_cell['tag'].encode())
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
                or definition['slot_crc']!=zlib.crc32(slot.encode())):
            raise ValueError('unverified clothing slot definition')
        candidates=[item for item in products if item.get('cname')==name]
        if len(candidates)!=1:raise ValueError('unique native product definition required')
        product=candidates[0];identity=product.get('item_id')
        if (type(identity) is not int or not 0<identity<=0xffffffff
                or product.get('embedded_item_id')!=identity or product.get('name_crc')!=definition['name_crc']):
            raise ValueError('native product identity mismatch')
        if not identity or identity in ids or name in names:raise ValueError('clothing catalog collision')
        ids.add(identity);names.add(name)
        result.append({'_item_id':identity,'item_id':identity,'_type':'STORE','price':0,
                       'cname':name,'tag_crcs':tags[:]})
    cell=copy.deepcopy(source_cell)
    cell.update(title=title,store_type=store_types[slot],tag=category,
                description='Regular clothing')
    directory['SWAGS'].insert(0,[[cell]])
    directory['version']+=1
    return result,directory
