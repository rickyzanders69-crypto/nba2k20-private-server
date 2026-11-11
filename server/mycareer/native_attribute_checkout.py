"""Opt-in native checkout using separate operator-verified career contracts."""
import binascii
import gzip
import json
from pathlib import Path
import struct

from server.mycareer.attribute_purchases import AttributePurchases
from server.mycareer.pricing import VC_PER_POINT
from tools.scripts.profile_sync_fixture import qword,result_records
from tools.scripts.response_fixture import _unwrap

QWORD=0x3D9E5089
IDENTIFIER=0x1423ADD2
ITEM_CRC=0xFD76CFBD
ITEM_TYPE=0xC1ED2239
SAVE_ID=0xD5E5F21D
ATTRIBUTE=0xBEB8F114
ACCOUNT='local-research-player'


def field_crc(name):
    return binascii.crc32(name.encode('ascii'))


def parse_checkout(request):
    if len(request)>65536:raise ValueError('checkout exceeds bound')
    raw,_=_unwrap(request)
    if not 16<=len(raw)<=(24*7+2)*16 or len(raw)%16 or raw[-16:]!=bytes(16):
        raise ValueError('invalid checkout framing')
    groups={}
    for offset in range(0,len(raw)-16,16):
        field,marker=struct.unpack_from('>II',raw,offset)
        if marker not in (QWORD,IDENTIFIER):raise ValueError('invalid checkout type')
        value=struct.unpack_from('>I' if marker==IDENTIFIER else '>Q',raw,offset+8)[0]
        groups.setdefault(field,[]).append((marker,value))
    items=groups.get(ITEM_CRC,[])
    count=len(items)
    if not 1<=count<=24:raise ValueError('invalid checkout item count')
    schema={ITEM_CRC:(IDENTIFIER,count),ITEM_TYPE:(IDENTIFIER,count),SAVE_ID:(QWORD,count),0x94C3C196:(QWORD,1)}
    for index in range(count):
        for suffix in ('FROM_LEVEL','TO_LEVEL','PRICE','CLOUD_SAVE_ID'):
            schema[field_crc(f'ITEM{index}_{suffix}')]=(QWORD,1)
    if set(schema)!=set(groups):raise ValueError('unexpected checkout fields')
    if any(len(groups[field])!=count or any(marker!=expected for marker,_ in groups[field])
           for field,(expected,count) in schema.items()):raise ValueError('invalid checkout multiplicity')
    changes=[];career_ids=set()
    for index,(_,name) in enumerate(items):
        if groups[ITEM_TYPE][index][1]!=ATTRIBUTE:raise ValueError('only attribute checkout supported')
        def value(suffix):return groups[field_crc(f'ITEM{index}_{suffix}')][0][1]
        previous,target=value('FROM_LEVEL'),value('TO_LEVEL')
        if not 0<=previous<target<=75 or value('PRICE')!=(target-previous)*VC_PER_POINT:
            raise ValueError('invalid checkout price or levels')
        career_ids.update((groups[SAVE_ID][index][1],value('CLOUD_SAVE_ID')))
        changes.append((name,previous,target))
    career_ids.add(groups[0x94C3C196][0][1])
    if len(career_ids)!=1 or len({name for name,_,_ in changes})!=count:
        raise ValueError('mixed career or duplicate attribute')
    return career_ids.pop(),changes


class NativeAttributeCheckout:
    def __init__(self,ledger,registry,verified_limits):
        paths = list(verified_limits) if isinstance(verified_limits, (list, tuple)) else [verified_limits]
        if not 1 <= len(paths) <= 64:
            raise ValueError('expected 1 to 64 verified careers')
        seeds = {}
        for path in paths:
            raw=Path(path).read_bytes()
            if len(raw)>16384:raise ValueError('verified limits exceed bound')
            limits=json.loads(raw)
            career_id,seed=self._validated_seed(limits,registry)
            if career_id in seeds:
                raise ValueError('duplicate verified career')
            seeds[career_id] = seed
        self.career_ids = frozenset(seeds)
        self.store = AttributePurchases(ledger)
        for career_id, seed in seeds.items():
            self.store.initialize_verified_career(account=ACCOUNT, career=str(career_id), attributes=seed)

    @staticmethod
    def _validated_seed(limits,registry):
        career_id=limits['career_id']
        if type(career_id) is not int:raise ValueError('invalid verified career')
        digest,caps=registry.attribute_caps(career_id)
        if limits.get('registration_digest')!=digest:raise ValueError('verified limits belong to another build')
        attributes=limits['attributes']
        if not isinstance(attributes,dict) or set(attributes)!={str(name) for name in caps}:
            raise ValueError('verified attribute set mismatch')
        seed={}
        for name,cap in caps.items():
            entry=attributes[str(name)]
            if type(entry.get('cap')) is not int or entry['cap']!=cap or type(entry.get('level')) is not int or entry['level']!=0:
                raise ValueError('only verified untouched new career supported')
            if type(entry.get('upgradeable')) is not bool:raise ValueError('missing verified attribute kind')
            if entry['upgradeable']:seed[name]=(0,cap)
        if len(seed)!=19:raise ValueError('expected 19 core upgrade attributes')
        return career_id,seed

    def add_verified_career(self,limits,registry):
        career_id,seed=self._validated_seed(limits,registry)
        self.store.initialize_verified_career(account=ACCOUNT,career=str(career_id),attributes=seed)
        self.career_ids=self.career_ids | {career_id}

    def purchase(self,request):
        career_id,changes=parse_checkout(request)
        if career_id not in self.career_ids:raise ValueError('checkout career is not verified')
        result=self.store.purchase(account=ACCOUNT,career=str(career_id),changes=changes)
        records=[result_records(),qword(0x93B1E1E4,result['balance_vc'])]
        for name,previous,target in result['changes']:
            records.extend((struct.pack('>IIII',0x2F228FB7,IDENTIFIER,name,0),
                            qword(0x1D85F783,previous),qword(0x8F3E5552,target)))
        return gzip.compress(b''.join(records)+bytes(16),mtime=0)

    def quote_levels_match(self,request):
        """Metadata-only reload verification after the normal quote validator."""
        raw,_=_unwrap(request)
        names=[];levels=[];careers=[]
        for offset in range(0,len(raw)-16,16):
            field,marker=struct.unpack_from('>II',raw,offset)
            if field==0x68B693B2:names.append(struct.unpack_from('>I',raw,offset+8)[0])
            elif field==0x6DBE0EA3:levels.append(struct.unpack_from('>Q',raw,offset+8)[0])
            elif field==SAVE_ID:careers.append(struct.unpack_from('>Q',raw,offset+8)[0])
        return (len(careers)==1 and careers[0] in self.career_ids and len(names)==len(levels)==19 and
                len(set(names))==19 and dict(zip(names,levels))==
                self.store.levels(account=ACCOUNT,career=str(careers[0])))
