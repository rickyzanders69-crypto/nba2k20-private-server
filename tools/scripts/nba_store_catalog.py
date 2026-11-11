"""Prepare private NBA team clothing from installed permanent products."""
import copy
import zlib
from server.stores.catalog import NBA_PAGE,valid_layout_image


def extend_nba_team_clothing(catalog,layout,definitions,products,selections):
    result,directory=copy.deepcopy(catalog),copy.deepcopy(layout)
    identities={item['item_id'] for item in result}
    pages=[]
    groups={'TEAM HOODIES':('hoodie_', 'TOP','SWAG_PREMIUM_SHIRTS'),
            'TEAM SHORTS':('basketball_shorts_', 'BOTTOMS','SWAG_PANTS_AND_SHORTS')}
    if set(selections)!=set(groups):raise ValueError('reviewed NBA groups required')
    for title,(prefix,slot,store_type) in groups.items():
        names=selections[title]
        if not isinstance(names,list) or not 1<=len(names)<=32 or len(set(names))!=len(names):
            raise ValueError('bounded unique NBA selections required')
        category='STORE_CATEGORY:SERVER_NBA_'+title.replace(' ','_')
        image=None
        for name in names:
            matches=[p for p in products if p.get('cname')==name]
            clothing=[d for d in definitions if d.get('cname')==name]
            if not name.startswith(prefix) or 'team_' not in name or len(matches)!=1 or len(clothing)!=1:
                raise ValueError('installed NBA team clothing required')
            product,definition=matches[0],clothing[0]
            identity=product.get('item_id')
            if (type(identity) is not int or not 0<identity<=0xffffffff or identity in identities or
                product.get('embedded_item_id')!=identity or product.get('flags')!=0x4004 or
                definition.get('slot_crc')!=zlib.crc32(slot.encode()) or
                definition.get('name_crc')!=zlib.crc32(name.encode()) or
                not valid_layout_image(product.get('thumbnail'))):
                raise ValueError('unverified NBA permanent clothing')
            identities.add(identity);image=image or product['thumbnail']
            tags=['TYPE:STORE',NBA_PAGE,'PAGE:CLOSET_PARK_CLOTHING','LOOK_CATEGORY:STREET',category]
            result.append(dict(_item_id=identity,item_id=identity,_type='STORE',price=0,cname=name,
                               tag_crcs=[zlib.crc32(tag.encode()) for tag in tags]))
        pages.append([[dict(cell_size='TWO_BY_ONE',store_type=store_type,description='NBA team clothing',
            title=title,flag='NONE',tag=category,logo_guid=image)]])
    directory['NBASTORE']=pages
    directory['version']+=1
    return result,directory


def extend_nba_store_apparel(catalog,layout,definitions,products,selections,images):
    """Append reviewed installed jerseys, team shirts and team beanies.

    0x404004 is the installed classic-player-jersey variant of permanent
    clothing; preserve its identity rather than manufacturing a new product.
    """
    groups={'CLASSIC JERSEYS':('jersey_', 'TOP', {0x404004}),
            'TEAM SHIRTS':('tshirt_ls_team_slogan_', 'TOP', {0x4004}),
            'TEAM BEANIES':('hat_beanie_express_', 'HEAD', {0x4004})}
    if set(selections)!=set(groups) or set(images)!=set(groups):
        raise ValueError('reviewed apparel groups required')
    result,directory=copy.deepcopy(catalog),copy.deepcopy(layout)
    identities={item['item_id'] for item in result}
    for title,(prefix,slot,flags) in groups.items():
        names=selections[title]
        if not isinstance(names,list) or not 1<=len(names)<=32 or len(set(names))!=len(names):
            raise ValueError('bounded unique NBA selections required')
        if not valid_layout_image(images[title]):raise ValueError('invalid NBA category image')
        category='STORE_CATEGORY:SERVER_NBA_'+title.replace(' ','_')
        for name in names:
            matches=[p for p in products if p.get('cname')==name]
            clothing=[d for d in definitions if d.get('cname')==name]
            if not name.startswith(prefix) or len(matches)!=1 or len(clothing)!=1:
                raise ValueError('installed NBA apparel required')
            product,definition=matches[0],clothing[0]
            identity=product.get('item_id')
            if (type(identity) is not int or not 0<identity<=0xffffffff or identity in identities or
                product.get('embedded_item_id')!=identity or product.get('flags') not in flags or
                definition.get('slot_crc')!=zlib.crc32(slot.encode()) or
                definition.get('name_crc')!=zlib.crc32(name.encode()) or
                not valid_layout_image(product.get('thumbnail'))):
                raise ValueError('unverified NBA apparel')
            identities.add(identity)
            tags=['TYPE:STORE',NBA_PAGE,'PAGE:CLOSET_PARK_CLOTHING','LOOK_CATEGORY:STREET',category]
            result.append(dict(_item_id=identity,item_id=identity,_type='STORE',price=0,cname=name,
                               tag_crcs=[zlib.crc32(tag.encode()) for tag in tags]))
        directory['NBASTORE'].append([[dict(cell_size='TWO_BY_ONE',store_type='SWAG_2KCOLLECTION',
            description='NBA apparel',title=title,flag='NONE',tag=category,logo_guid=images[title])]])
    directory['version']+=1
    return result,directory
