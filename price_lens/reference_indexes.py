"""Read public release indexes; canonical IDs and names must independently agree."""
from html.parser import HTMLParser
import re
from .domain import key


class ReleaseIndex(HTMLParser):
    def __init__(self,kind):
        super().__init__();self.kind=kind;self.tag=None;self.identity=None;self.words=[];self.rows={};self.ambiguous=set()

    def handle_starttag(self,tag,attrs):
        if self.tag:return
        attrs=dict(attrs)
        match=(re.fullmatch(r'/msclassic/(?:en/)?maps/(\d{1,10})',attrs.get('href','')) if self.kind=='maps' and tag=='a'
            else re.fullmatch(r'quest-(\d{1,10})',attrs.get('aria-controls','')) if self.kind=='quests' and tag=='button' else None)
        if match:self.tag=tag;self.identity=int(match[1]);self.words=[]

    def handle_data(self,value):
        if self.tag:self.words.append(value)

    def handle_endtag(self,tag):
        if tag!=self.tag:return
        text=''.join(self.words).strip();identity=self.identity;self.tag=None
        if identity in self.rows and self.rows[identity]!=text:self.rows.pop(identity);self.ambiguous.add(identity)
        if identity not in self.ambiguous:self.rows[identity]=text


# Exact internal reset and companion records. A future reuse of the
# same ID with a different title must be reviewed again.
QUEST_HELPERS = {
    (7707,'Midnight Rest Quest'),
    (500024,'[Event] Tasty Snowball from Happyville'),
    (500029,'[Event] Winter Box'),
}


def release_name(kind,row,label):
    if kind=='quests' and (row.get('id'),row['name']) in QUEST_HELPERS:
        return False
    name=key(row['name']);label=key(label).removeprefix('+ ').removesuffix(' (town)').strip()
    if name==label:return True
    chain=row.get('chain')
    region=row.get('region')
    suffix=r'(?: \('+re.escape(key(region))+r'\))?' if region in ('Warrior','Magician','Bowman','Thief') else ''
    return bool(kind=='quests' and chain and re.fullmatch(re.escape(key(chain))+r'\s+\(\d+[a-z]?\)\s*'+re.escape(name)+suffix,label))


BASE='https://meowdb.com/msclassic/'


class MonsterIndex(HTMLParser):
    """Read the public table's ID/name/level/HP, without scripts or a browser."""
    def __init__(self):
        super().__init__();self.rows={};self.ambiguous=set();self.cells=None;self.cell=None;self.link=None;self.words=[];self.headers=[];self.head=False;self.in_link=False

    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.cells=[];self.link=None
        elif tag in ('td','th') and self.cells is not None:self.cell=[];self.head=tag=='th'
        elif tag=='a' and self.cell is not None:
            href=dict(attrs).get('href','');match=re.fullmatch(r'/msclassic/(?:en/)?monsters/(\d+)',href)
            if match:self.link=(int(match[1]),'');self.words=[];self.in_link=True

    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
        if self.in_link:self.words.append(data)

    def handle_endtag(self,tag):
        if tag=='a' and self.in_link:self.link=(self.link[0],''.join(self.words).strip());self.words=[];self.in_link=False
        elif tag in ('td','th') and self.cell is not None:
            self.cells.append(''.join(self.cell).strip());self.cell=None
        elif tag=='tr' and self.cells is not None:
            if self.head and self.cells:self.headers=self.cells
            elif self.link and len(self.cells)>=4 and self.headers and self.headers[2].startswith('LV') and self.headers[3]=='HP':
                try:
                    identity,name=self.link;level=int(self.cells[2].replace(',',''));hp=int(self.cells[3].replace(',',''))
                    key=str(identity);proof={'name':name,'level':level,'hp':hp}
                    if key in self.rows and self.rows[key]!=proof:self.rows.pop(key);self.ambiguous.add(key)
                    if key not in self.ambiguous:self.rows[key]=proof
                except ValueError:pass
            self.cells=None;self.cell=None;self.link=None;self.head=False
