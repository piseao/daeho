"""Public RSS/link index only. No accounts, attachments, personal profiles or AI input."""
import argparse,copy,datetime as dt,hashlib,html,ipaddress,json,re,socket,time,urllib.request,urllib.error,urllib.parse,urllib.robotparser,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
UA='SDNFJobsIndexer/1.0 (+https://sodonotfear.com/contact/)'
MAX_BYTES=2_000_000
NOW=lambda:dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
REGIONS={'서울':['서울특별시','서울시','서울'],'부산':['부산광역시','부산시','부산'],'대구':['대구광역시','대구시','대구'],'인천':['인천광역시','인천시','인천'],'광주':['광주광역시'],'대전':['대전광역시','대전시','대전'],'울산':['울산광역시','울산시','울산'],'세종':['세종특별자치시','세종시'],'경기':['경기도','경기'],'강원':['강원특별자치도','강원도'],'충북':['충청북도','충북'],'충남':['충청남도','충남'],'전북':['전북특별자치도','전라북도','전북'],'전남':['전라남도','전남'],'경북':['경상북도','경북'],'경남':['경상남도','경남'],'제주':['제주특별자치도','제주도']}
CITIES={'수원':'경기','용인':'경기','성남':'경기','고양':'경기','부천':'경기','안산':'경기','안양':'경기','의정부':'경기','양주':'경기','양평':'경기','화성':'경기','김포':'경기','파주':'경기','남양주':'경기','평택':'경기','이천':'경기','의왕':'경기','광명':'경기','천안':'충남','아산':'충남','당진':'충남','서산':'충남','청주':'충북','충주':'충북','제천':'충북','원주':'강원','춘천':'강원','강릉':'강원','전주':'전북','익산':'전북','군산':'전북','목포':'전남','순천':'전남','여수':'전남','포항':'경북','경주':'경북','구미':'경북','안동':'경북','창원':'경남','김해':'경남','진주':'경남'}
DENOMS=[('대한예수교장로회(통합)',r'(?:대한예수교장로회|예장)\s*[（(]?\s*통합'),('대한예수교장로회(합동)',r'(?:대한예수교장로회|예장)\s*[（(]?\s*합동(?!개혁)'),('대한예수교장로회(합신)',r'(?:대한예수교장로회|예장)\s*[（(]?\s*합신'),('기독교대한감리회',r'기독교대한감리회'),('한국기독교장로회',r'한국기독교장로회'),('기독교대한성결교회',r'기독교대한성결교회')]
def clean(s):
 s=re.sub(r'<(?:script|style)\b[^>]*>[\s\S]*?</(?:script|style)>',' ',str(s),flags=re.I)
 return re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]*>',' ',s))).strip()
def redact(s):
 s=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}','[연락처는 원문 확인]',s)
 s=re.sub(r'(?<!\d)0\d{1,2}[-. )]\d{3,4}[-. ]\d{4}(?!\d)','[연락처는 원문 확인]',s)
 return s

def safe_target(url,source):
 u=urllib.parse.urlsplit(url);home=urllib.parse.urlsplit(source['home'])
 if u.scheme!='https' or u.hostname!=home.hostname or u.username or u.password or u.port not in (None,443):raise ValueError('공식 출처의 https 주소만 요청합니다.')
 for entry in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM):
  if not ipaddress.ip_address(entry[4][0]).is_global:raise ValueError('비공개 네트워크 주소는 수집하지 않습니다.')
 return url
class Redirect(urllib.request.HTTPRedirectHandler):
 def __init__(self,source):self.source=source
 def redirect_request(self,req,fp,code,msg,headers,newurl):safe_target(newurl,self.source);return super().redirect_request(req,fp,code,msg,headers,newurl)
def fetch(url,source,opener=None):
 safe_target(url,source);opener=opener or urllib.request.build_opener(Redirect(source))
 for attempt in range(2):
  try:
   with opener.open(urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'application/rss+xml, application/atom+xml, text/html;q=0.8, text/plain;q=0.8'}),timeout=20) as r:
    raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError('응답 용량 한도를 초과했습니다.')
    charset=r.headers.get_content_charset() or 'utf-8'
    return raw.decode(charset,errors='replace')
  except urllib.error.HTTPError as e:
   if e.code not in (429,500,502,503,504) or attempt:raise
  except (TimeoutError,urllib.error.URLError):
   if attempt:raise
  time.sleep(2)
 raise RuntimeError('수집 실패')
def robots(source,fetcher=fetch):
 url=urllib.parse.urljoin(source['home'],'/robots.txt')
 try:text=fetcher(url,source)
 except urllib.error.HTTPError as e:
  if e.code in (404,410):return None
  raise
 rp=urllib.robotparser.RobotFileParser();rp.parse(text.replace('\\r\\n','\n').splitlines())
 for target in [source['board'],source.get('feed','')]:
  if target and not rp.can_fetch(UA,target):raise ValueError('robots.txt가 일반 수집기의 해당 경로를 허용하지 않습니다.')
 return rp

def extract(title,description,source,posted=None):
 title=redact(clean(title))[:240];title=re.sub(r'[（(]\s*담임\s*목사\s*[:：][^）)]*[）)]','',title);title=clean(title);text=redact(clean(description));evidence={};reasons=[]
 def record(k,value,proof):evidence[k]={'value':value,'text':redact(proof)[:180],'basis':'공식 RSS 원문에 명시'};return value
 # A source school never establishes denomination. Only the advertisement text does.
 denominations=[(name,m.group()) for name,pat in DENOMS if (m:=re.search(pat,title+' '+text))]
 if len(denominations)==1:denomination=record('denomination',*denominations[0]);family='감리교' if '감리' in denomination else '성결교' if '성결' in denomination else '장로교'
 else:denomination='미확인';family='미확인';reasons.append('교단 미명시' if not denominations else '교단 표현 충돌')
 # Location uses an explicit location/address label or bracketed area, not unrelated seminary addresses.
 location_match=re.search(r'(?:교회\s*(?:주소|위치)|소재지|사역\s*지역|근무\s*지역|주소)\s*[:：]\s*([^\n]{1,140})',text)
 loc=(location_match.group(1)[:140] if location_match else '')+' '+title
 region='미확인';district='';locations=[]
 for r,variants in REGIONS.items():
  if any(re.search(r'(?<![가-힣])'+re.escape(v)+r'(?![가-힣])',loc) for v in variants):locations.append(r)
 if not locations:
  for city,r in CITIES.items():
   if re.search(r'(?:^|\s|/|ㆍ)'+city+r'(?:시|군|\s|/|$)',loc):locations.append(r)
 if len(set(locations))==1:
  region=record('region',locations[0],loc);m=re.search(r'([가-힣]{2,8}(?:시|군|구))\b',loc)
  if m and not m.group().endswith(('특별시','광역시')):district=record('district',m.group(),loc)
 else:reasons.append('지역 미명시' if not locations else '지역 표현 충돌')
 cm=re.search(r'교회명\s*[:：]\s*([가-힣A-Za-z0-9·\s]{1,35}?교회)',text)
 if not cm:cm=re.search(r'([가-힣A-Za-z0-9·]{2,24}교회)',title)
 church=record('church',cm.group(1),cm.group()) if cm else '교회명 미확인'
 if not cm:reasons.append('교회명 미확인')
 roletext=title+' '+(re.search(r'(?:모집\s*(?:직책|대상|분야)|청빙\s*분야)\s*[:：]\s*(.{1,120})',text).group(1) if re.search(r'(?:모집\s*(?:직책|대상|분야)|청빙\s*분야)\s*[:：]\s*(.{1,120})',text) else '')
 roles=[]
 for label,pat in [('담임목사',r'담임\s*목사'),('부목사',r'부\s*목사'),('교육전도사',r'교육\s*전도사'),('전도사',r'전도사'),('목사',r'목사')]:
  if re.search(pat,roletext):roles.append(label)
 if any(x in roles for x in ['담임목사','부목사']):roles=[x for x in roles if x!='목사']
 if '교육전도사' in roles and not re.search(r'(?<!교육)\b전도사',roletext):roles=[x for x in roles if x!='전도사']
 if not roles:reasons.append('직책 미명시')
 works=[]
 for label,pat in [('준전임',r'준\s*전임'),('파트타임',r'파트(?:타임)?|part[- ]?time'),('전임',r'(?<!준)전임|풀타임|full[- ]?time')]:
  if re.search(pat,roletext,re.I):works.append(label)
 if len(roles)>1 and len(works)>1:reasons.append('복수 직책·근무 형태의 개별 조건은 원문 확인 필요')
 fields=[name for name,pat in [('청년',r'청년'),('청소년',r'중고등|청소년|중등|고등'),('어린이',r'어린이|아동|유치|유아|영아|초등'),('찬양',r'찬양|성가'),('행정',r'행정')] if re.search(pat,roletext)]
 for key,value in [('roles',roles),('workTypes',works),('fields',fields)]:
  if value:record(key,value,roletext[:180])
 deadline='';deadlineText='미기재';dm=re.search(r'(?:마감일|접수\s*마감|제출\s*(?:기한|마감)|접수\s*기간)\s*[:：]?\s*(\d{4})[.년/-]\s*(\d{1,2})[.월/-]\s*(\d{1,2})',text)
 if dm:
  try:deadline=dt.date(*map(int,dm.groups())).isoformat();deadlineText=record('deadline',deadline,dm.group())
  except ValueError:reasons.append('마감일 형식 확인 필요')
 elif re.search(r'(?:모집|청빙|채용)\s*(?:완료|마감)?\s*시\s*까지',text):deadlineText='모집 시까지'
 status='closed' if re.search(r'\[(?:모집완료|청빙완료|마감|채용완료)\]|\((?:모집완료|청빙완료|채용완료)\)',title) else 'open'
 # Retain short factual conditions only where an explicit label exists.
 def fact(key,pattern,missing,maxlen=130):
  m=re.search(pattern+r'\s*[:：]\s*(.{1,'+str(maxlen)+r'})',text)
  if not m:return missing
  value=re.split(r'(?:[1-9][.．)]|(?:지원(?:자격)?|문의|접수|제출|연락처|전화|사택|사례비|자격|근무\s*(?:일|시간)?|사역\s*시간)\s*[:：])',m.group(1))[0].strip(' -·')
  if not value or '[연락처' in value:return missing
  return record(key,value,value)
 qualifications=fact('qualifications',r'(?:지원\s*자격|자격\s*조건)','원문에서 확인')
 compensation=fact('compensation',r'(?:사례비|사례|생활비\(사례비\))','미기재·원문 확인',80)
 schedule=fact('schedule',r'(?:근무\s*(?:일|시간)|사역\s*시간)','미기재·원문 확인',80)
 housing=fact('housing',r'(?:사택|주거\s*지원)','미기재·원문 확인',80)
 # No personal contact, dossier or broad copied description is retained.
 return dict(title=title,church=church,churchURL='',family=family,denomination=denomination,region=region,district=district,roles=roles,workTypes=works,fields=fields,qualifications=qualifications,compensation=compensation,schedule=schedule,housing=housing,applicationMethod='원문 접수 안내에서 확인',deadline=deadline,deadlineText=deadlineText,postedAt=posted,sourceModifiedAt=None,status=status,summary=' · '.join([church,region,denomination,*roles,*works]),evidence=evidence,reviewReasons=reasons,bodyHash=hashlib.sha256((title+' '+text).encode()).hexdigest(),reviewRequired=church=='교회명 미확인' or not roles or len(roles)>1 and len(works)>1)

def parse_rss(xml,source):
 if '<!DOCTYPE' in xml.upper() or '<!ENTITY' in xml.upper():raise ValueError('외부 엔티티가 있는 XML은 처리하지 않습니다.')
 xml=re.sub(r'&(?!#\d+;|#x[0-9A-Fa-f]+;|amp;|lt;|gt;|quot;|apos;)', '&amp;', xml)
 root=ET.fromstring(xml);items=root.findall('.//item')
 if not items:items=root.findall('{http://www.w3.org/2005/Atom}entry')
 result=[]
 from email.utils import parsedate_to_datetime
 for item in items[:min(source.get('maxItems',30),50)]:
  def value(name):return item.findtext(name) or item.findtext('{http://www.w3.org/2005/Atom}'+name) or ''
  title=value('title');link=value('link')
  if not link:
   el=item.find('{http://www.w3.org/2005/Atom}link');link=el.get('href','') if el is not None else ''
  link=urllib.parse.urljoin(source['home'],link)
  if urllib.parse.urlsplit(link).hostname!=urllib.parse.urlsplit(source['home']).hostname:continue
  if not re.search('청빙|구인|모집|교역자|전도사|목사',clean(title)):continue
  if re.search('이용\s*(방법|안내)|게시판|사기|결과\s*발표',clean(title)):continue
  posted=None;rawdate=value('pubDate') or value('published') or value('updated')
  if rawdate:
   try:posted=parsedate_to_datetime(rawdate).astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
   except Exception:
    try:
     parsed=dt.datetime.fromisoformat(re.sub(r'\.\d+(?=Z|[+-]\d\d|$)','',rawdate).replace('Z','+00:00'));posted=(parsed.astimezone(dt.timezone(dt.timedelta(hours=9))) if parsed.tzinfo else parsed).date().isoformat()
    except ValueError:pass
  info=extract(title,value('description') or value('summary') or value('content'),source,posted)
  info.update(sourceId=source['id'],sourceURL=link,sourceID=value('guid') or value('id') or link)
  info['id']=source['id']+'-'+hashlib.sha256(info['sourceID'].encode()).hexdigest()[:16];result.append(info)
 if not items:raise ValueError('RSS/Atom 게시 항목이 없어 구조 변경 여부를 확인해야 합니다.')
 return result

def collect(sources,state,fetcher=fetch,now=None):
 now=now or NOW();out=copy.deepcopy(state);byid={r['id']:r for r in out['records']};states=out['sourceStates'];errors=[];newcount=changed=0
 for source in sources['sources']:
  s=states.setdefault(source['id'],{})
  if not source.get('enabled'):s.update(status='disabled',reason=source['policy']['evidence']);continue
  s.update(lastAttemptAt=now)
  try:
   if source['policy']['mode']!='index-only' or source.get('adapter')!='rss':raise ValueError('검토 완료된 RSS 색인용 출처만 지원합니다.')
   robots(source,fetcher);time.sleep(min(5,max(1,source.get('intervalSeconds',2))))
   records=parse_rss(fetcher(source['feed'],source),source)
   if not records:raise ValueError('청빙 항목이 없어 이전 자료를 보존하고 검토가 필요합니다.')
   for record in records:
    old=byid.get(record['id']);record['lastCheckedAt']=now;record['firstCollectedAt']=old['firstCollectedAt'] if old else now;record['history']=copy.deepcopy(old.get('history',[])) if old else [];record['originalPostedAt']=(old.get('originalPostedAt') or old.get('postedAt') or record['postedAt']) if old else record['postedAt'];record['currentPostedAt']=record['postedAt'];record['postedAt']=record['originalPostedAt'] or record['postedAt'];record['repostedAt']=record['currentPostedAt'] if record['currentPostedAt']!=record['postedAt'] else None
    if old and (old.get('bodyHash')!=record['bodyHash'] or old.get('currentPostedAt',old.get('postedAt'))!=record.get('currentPostedAt')):
     keys=['title','church','denomination','region','district','roles','workTypes','fields','deadline','status'];diff=[k for k in keys if old.get(k)!=record.get(k)];record['history'].append({'at':now,'kind':'source-updated','fields':diff or ['원문 수정 감지']});record['history']=record['history'][-40:];changed+=1
    elif not old:record['history']=[{'at':now,'kind':'first-collected','fields':[]}];newcount+=1
    byid[record['id']]=record
   s.update(status='ok',lastSuccessAt=now,error=None,lastCount=len(records),httpAccess='public-rss')
  except Exception as error:
   s.update(status='error',error=str(error)[:250]);errors.append(source['id'])
 # Automatic merge only for identical material with a complete factual identity.
 groups={}
 for r in sorted(byid.values(),key=lambda r:(r['firstCollectedAt'],r['id'])):
  r.pop('autoMergeInto',None)
  if r.get('district') and r.get('denomination')!='미확인' and r.get('church')!='교회명 미확인' and r.get('roles') and r.get('postedAt'):
   key=(r['bodyHash'],r['church'],r['region'],r['district'],r['denomination'],tuple(r['roles']),tuple(r['workTypes']),r['postedAt'])
   if key in groups:r['autoMergeInto']=groups[key]
   else:groups[key]=r['id']
 out['records']=sorted(byid.values(),key=lambda r:r['id']);out['updatedAt']=now;out['lastRun']={'at':now,'new':newcount,'changed':changed,'errors':errors,'enabled':sum(s.get('enabled',False) for s in sources['sources']),'collected':sum(s.get('lastCount',0) for s in states.values() if s.get('lastSuccessAt')==now)}
 return out

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--strict',action='store_true');args=parser.parse_args()
 sources=json.loads((ROOT/'content/job-sources.json').read_text());state=json.loads((ROOT/'content/jobs-collected.json').read_text());result=collect(sources,state)
 target=ROOT/'content/jobs-collected.json';temp=target.with_suffix('.tmp');temp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');temp.replace(target)
 print(json.dumps(result['lastRun'],ensure_ascii=False))
 if result['lastRun']['errors']:
  print('::warning::일부 청빙 출처의 수집이 실패했습니다. 기존 공고를 보존했습니다.')
  if args.strict:raise SystemExit(1)
if __name__=='__main__':main()
