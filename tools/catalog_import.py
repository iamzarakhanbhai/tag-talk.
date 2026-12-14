"""Import reviewed-source CSV exports as unpublished drafts. Python 3 standard library only."""
import argparse,csv,json,os,urllib.request,urllib.parse,datetime
CATS={'beauty','fashion','lifestyle','food_drinks','sport_wellness','home_design','skincare','makeup','clothing'}
FMTS={'native','ugc','pr','collab','campaign','ambassador'}
def required(row,k):
    v=row.get(k,'').strip()
    if not v: raise ValueError('Missing '+k)
    return v
def url(row,k):
    v=required(row,k)
    p=urllib.parse.urlsplit(v)
    if p.scheme!='https' or not p.hostname or p.username or p.password: raise ValueError('Invalid '+k)
    return v
def tags(row,k,allowed):
    v=list(dict.fromkeys(x.strip() for x in row.get(k,'').split('|') if x.strip()))
    if set(v)-allowed: raise ValueError('Invalid '+k)
    return v
def date(row,k):
    v=row.get(k,'').strip()
    return datetime.date.fromisoformat(v).isoformat() if v else None
def parse(kind,row):
    d={'source_url':url(row,'source_url'),'categories':tags(row,'categories',CATS)}
    if kind=='creators':
        d.update(name=required(row,'name'),platform=required(row,'platform').lower(),external_id=required(row,'external_id'),profile_url=url(row,'profile_url'),country=row.get('country','').strip() or None,city=row.get('city','').strip() or None,bio=row.get('bio','').strip() or None)
        f=row.get('followers','').strip()
        if f:
            d['followers']=int(f)
            if d['followers']<0: raise ValueError('Negative followers')
            d['followers_checked_at']=date(row,'followers_checked_at')
            if not d['followers_checked_at']: raise ValueError('Followers require observation date')
    elif kind=='brands':
        d.update(name=required(row,'name'),website=url(row,'website'))
    else:
        d.update(title=required(row,'title'),formats=tags(row,'formats',FMTS),published_on=date(row,'published_on'),summary=row.get('summary','').strip() or None)
        d['_creator']=row.get('creator_external_id','').strip()
        d['_platform']=required(row,'creator_platform').lower() if d['_creator'] else None
        d['_brand']=url(row,'brand_website')
    return d
def main():
    p=argparse.ArgumentParser()
    p.add_argument('kind',choices=['creators','brands','integrations'])
    p.add_argument('csvfile')
    p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    with open(a.csvfile,encoding='utf-8-sig',newline='') as f:
        rows=[parse(a.kind,r) for r in csv.DictReader(f)]
    print('Validated rows:',len(rows))
    if not a.apply: return
    base=os.environ['SUPABASE_URL'].rstrip('/')
    key=os.environ['SUPABASE_SERVICE_ROLE_KEY']
    def req(table,params,body=None):
        headers={'apikey':key,'Authorization':'Bearer '+key,'Content-Type':'application/json','Prefer':'resolution=ignore-duplicates,return=representation'}
        r=urllib.request.Request(base+'/rest/v1/catalog_'+table+'?'+urllib.parse.urlencode(params),data=None if body is None else json.dumps(body).encode(),headers=headers)
        with urllib.request.urlopen(r,timeout=30) as resp: return json.load(resp)
    if a.kind=='integrations':
        for d in rows:
            creator,platform=d.pop('_creator'),d.pop('_platform')
            c=req('creators',{'select':'id','platform':'eq.'+platform,'external_id':'eq.'+creator}) if creator else []
            b=req('brands',{'select':'id','website':'eq.'+d.pop('_brand')})
            if (creator and len(c)!=1) or len(b)!=1: raise ValueError('Missing or ambiguous creator/brand')
            d.update(creator_id=c[0]['id'] if creator else None,brand_id=b[0]['id'])
    conflict={'creators':'platform,external_id','brands':'website','integrations':'source_url'}[a.kind]
    count=0
    for i in range(0,len(rows),100):
        count+=len(req(a.kind,{'on_conflict':conflict},rows[i:i+100]))
    print('Inserted drafts:',count,'; duplicates skipped:',len(rows)-count)
if __name__=='__main__': main()
