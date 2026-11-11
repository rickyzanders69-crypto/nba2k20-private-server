"""Build private Swags test content from reviewed, installed clothing metadata.

No game definitions are bundled. Product IDs must resolve in the installed
product registry as well as the clothing registry. The native STREET tag occurs on the
installed fallback's casual clothing. Outputs still require native validation.
"""
import copy
import zlib


def extend_native_socks(catalog, layout, definitions, selected_names, products, *, logo_guid):
    return extend_native_accessories(catalog, layout, definitions, selected_names, products,
                                     group="SOCKS", logo_guid=logo_guid)


def extend_native_accessories(catalog, layout, definitions, selected_names, products, *, group, logo_guid):
    """Prepare a bounded accessory candidate; each new group needs native testing.

    Ordinary products use the measured 0x4004 flags. The leg-sleeve candidate
    additionally accepts the measured Park After Dark flags for that group only.
    No top, shoe, or suit eligibility tags are copied onto accessories.
    """
    from server.stores.catalog import valid_layout_image
    if not valid_layout_image(logo_guid):
        raise ValueError('invalid socks category image')
    if (not isinstance(selected_names, list) or not 1 <= len(selected_names) <= 32
            or any(not isinstance(name, str) for name in selected_names)
            or len(set(selected_names)) != len(selected_names)):
        raise ValueError('select unique reviewed socks')
    groups = {'SOCKS': {'acc_sock_': 'SOCKS'},
              'HEADBANDS': {'acc_headband_': 'HEAD'},
              'ARM SLEEVES': {'acc_armsleeve_full_': ('ARM_LEFT', 'ARM_RIGHT')},
              'WRISTBANDS': {'acc_wristband_short_': ('WRIST_LEFT', 'WRIST_RIGHT')},
              'LEG SLEEVES': {'acc_legsleeve_': ('LEG_LEFT', 'LEG_RIGHT'),
                              'acc_leglseeve_': ('LEG_LEFT', 'LEG_RIGHT')}}
    if group not in groups:
        raise ValueError('unreviewed accessory group')
    category = 'STORE_CATEGORY:SERVER_' + group.replace(' ', '_')
    if any(cell.get('tag') == category for page in layout['SWAGS'] for row in page for cell in row):
        raise ValueError('socks category already exists')
    result, directory = copy.deepcopy(catalog), copy.deepcopy(layout)
    ids = {item['item_id'] for item in catalog}
    names = {item['cname'] for item in catalog}
    tags = [zlib.crc32(tag.encode()) for tag in (
        'TYPE:STORE', 'PAGE:TKWORLD_PARK_CLOTHING_STORE',
        'PAGE:CLOSET_PARK_CLOTHING', 'LOOK_CATEGORY:STREET', category)]
    for name in selected_names:
        prefix = next((key for key in groups[group] if name.startswith(key)), None)
        if prefix is None:
            raise ValueError('accessory name does not match group')
        slot = groups[group][prefix]
        if isinstance(slot, tuple):
            slot = slot[0] if name.endswith('_left') else slot[1] if name.endswith('_right') else ''
        if (not name.startswith(prefix) or not slot or len(name) > 127
                or not all(c.isascii() and (c.isalnum() or c == '_') for c in name)):
            raise ValueError('invalid sock name')
        matches = [item for item in definitions if item.get('cname') == name]
        candidates = [item for item in products if item.get('cname') == name]
        if len(matches) != 1 or len(candidates) != 1:
            raise ValueError('unique native sock definitions required')
        definition, product = matches[0], candidates[0]
        identity = product.get('item_id')
        if (definition.get('name_crc') != zlib.crc32(name.encode())
                or definition.get('slot_crc') != zlib.crc32(slot.encode())
                or type(identity) is not int or not 0 < identity <= 0xffffffff
                or product.get('embedded_item_id') != identity
                or product.get('flags') not in ({0x4004, 0x544004} if group == 'LEG SLEEVES' else {0x4004})):
            raise ValueError('unverified native sock product')
        if identity in ids or name in names:
            raise ValueError('sock catalog collision')
        ids.add(identity); names.add(name)
        result.append({'_item_id': identity, 'item_id': identity, '_type': 'STORE',
                       'price': 0, 'cname': name, 'tag_crcs': tags[:]})
    directory['SWAGS'].insert(0, [[{
        'cell_size': 'TWO_BY_ONE', 'store_type': 'SWAG_2KCOLLECTION',
        'description': 'Neighborhood accessories', 'title': group, 'flag': 'NONE',
        'tag': category, 'logo_guid': logo_guid}]])
    directory['version'] += 1
    return result, directory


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


def extend_native_sneakers(catalog, layout, fallback_items, products):
    """Preserve native sneaker colorway IDs/tags; do not synthesize shoe models."""
    category='STORE_CATEGORY:SERVER_SNEAKERS'
    result=copy.deepcopy(catalog);directory=copy.deepcopy(layout)
    if any(cell.get('tag')==category for page in directory['SWAGS'] for row in page for cell in row):
        raise ValueError('sneaker category already exists')
    ids={item['item_id'] for item in result};selected=[]
    for product in products:
        identity=product.get('item_id');flags=product.get('flags')
        # Native shoe products use equipment kind 1 and shoe-category bits A000.
        # Dress shoes are kind 3 and must not enter this adapter.
        if type(flags) is not int or flags&0x7f!=1 or flags&0x1e000!=0xa000:
            continue
        if type(identity) is not int or not 0<identity<=0xffffffff or product.get('embedded_item_id')!=identity:
            raise ValueError('native sneaker identity mismatch')
        matches=[item for item in fallback_items if item.get('item_id')==identity]
        if len(matches)!=1:raise ValueError('unique native sneaker price template required')
        item=copy.deepcopy(matches[0]);name=product.get('cname')
        if not isinstance(name,str) or not name or not all(c.isascii() and (c.isalnum() or c=='_') for c in name):
            raise ValueError('invalid native sneaker name')
        if item.get('_item_id')!=identity or item.get('_type')!='STORE' or identity in ids:
            raise ValueError('native sneaker catalog collision')
        tags=item.get('tag_crcs')
        if not isinstance(tags,list) or not tags or any(type(tag) is not int or not 0<=tag<=0xffffffff for tag in tags):
            raise ValueError('native sneaker tags required')
        item.update(cname=name,price=0)
        item['tag_crcs']=list(dict.fromkeys(tags+[zlib.crc32(tag.encode()) for tag in
            ('TYPE:STORE','PAGE:TKWORLD_PARK_CLOTHING_STORE',category)]))
        ids.add(identity);selected.append(item)
    if not 1<=len(selected)<=32:raise ValueError('bounded native sneaker selection required')
    result.extend(selected)
    cell=copy.deepcopy(directory['SWAGS'][0][0][0])
    cell.update(title='SNEAKERS',description='Neighborhood sneakers',store_type='SWAG_2KCOLLECTION',tag=category)
    directory['SWAGS'].insert(0,[[cell]]);directory['version']+=1
    return result,directory


def organize_sneaker_brands(catalog, layout, groups):
    """Reorganize reviewed sneaker IDs without changing prices or ownership IDs."""
    result=copy.deepcopy(catalog);directory=copy.deepcopy(layout)
    source='STORE_CATEGORY:SERVER_SNEAKERS';source_crc=zlib.crc32(source.encode())
    sneakers={item['item_id']:item for item in result if source_crc in item['tag_crcs']}
    pages=[index for index,page in enumerate(directory['SWAGS'])
           if any(cell['tag']==source for row in page for cell in row)]
    if len(pages)!=1 or not sneakers or not isinstance(groups,list) or not 1<=len(groups)<=8:
        raise ValueError('one reviewed sneaker directory required')
    source_page=directory['SWAGS'][pages[0]]
    if len(source_page)!=1 or len(source_page[0])!=1:
        raise ValueError('standalone sneaker directory required')
    cells=[];seen=set();titles=set()
    for title,identities in groups:
        if (not isinstance(title,str) or not title or len(title)>32
                or not all(c.isascii() and (c.isupper() or c.isdigit() or c==' ') for c in title)
                or title in titles or not isinstance(identities,list) or not identities):
            raise ValueError('invalid sneaker brand group')
        titles.add(title);category='STORE_CATEGORY:SHOES_'+title.replace(' ','_')
        for identity in identities:
            if type(identity) is not int or identity not in sneakers or identity in seen:
                raise ValueError('unknown or repeated sneaker identity')
            seen.add(identity);tags=sneakers[identity]['tag_crcs']
            sneakers[identity]['tag_crcs']=[tag for tag in tags if tag!=source_crc]+[zlib.crc32(category.encode())]
        cell=copy.deepcopy(source_page[0][0]);cell.update(title=title+' SNEAKERS',tag=category)
        cells.append(cell)
    if seen!=set(sneakers):raise ValueError('every sneaker must have one brand group')
    directory['SWAGS'][pages[0]]=[cells];directory['version']+=1
    return result,directory


def bind_installed_category_images(layout, bindings, installed_assets):
    """Require one installed local thumbnail for every directory category."""
    from server.stores.catalog import valid_layout_image
    result=copy.deepcopy(layout)
    cells=[cell for page in result['SWAGS'] for row in page for cell in row]
    tags={cell['tag'] for cell in cells}
    if not isinstance(bindings,dict) or set(bindings)!=tags:
        raise ValueError('complete category image mapping required')
    installed={asset.casefold() for asset in installed_assets}
    for cell in cells:
        path=bindings[cell['tag']]
        if (not valid_layout_image(path) or path.startswith('store/image/')
                or path.casefold() not in installed):
            raise ValueError('installed category thumbnail required')
        cell['logo_guid']=path
    result['version']+=1
    return result


def add_shoe_store_layout(layout):
    """Reuse the reviewed sneaker brand categories in native FOOTLOCKER pages."""
    result = copy.deepcopy(layout)
    if 'FOOTLOCKER' in result:
        raise ValueError('shoe store layout already exists')
    tags = ['STORE_CATEGORY:SHOES_NIKE', 'STORE_CATEGORY:SHOES_ADIDAS',
            'STORE_CATEGORY:SHOES_JORDAN']
    cells = [c for page in result['SWAGS'] for row in page for c in row]
    selected = []
    for tag in tags:
        matches = [c for c in cells if c['tag'] == tag]
        if len(matches) != 1:
            raise ValueError('one reviewed directory per sneaker brand required')
        selected.append(copy.deepcopy(matches[0]))
    result['FOOTLOCKER'] = [[selected]]
    result['version'] += 1
    return result
