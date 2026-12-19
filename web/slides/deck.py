"""The PowerPoint file and what belongs to it.

  python web/slides/deck.py <web folder with slide/NN-day.jpg> <https address of slide> <out folder>

Every slide holds one content add-in that fills it. All share one manifest; which stop a slide shows stands in the
add-in's settings ("leg"). Where the add-in is not installed, PowerPoint shows the photograph of the room instead.
"""
import datetime
import io
import json
import pathlib
import sys
import uuid
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from PIL import Image, ImageDraw

here = pathlib.Path(__file__).resolve().parent
folder, address, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
stops = json.loads((here / 'stops.json').read_text('utf-8'))
out.mkdir(parents=True, exist_ok=True)
site = address.rsplit('/', 1)[0]
guid = str(uuid.uuid5(uuid.NAMESPACE_URL, address))
NAME, W, H = '깊은마당집 드론 투어', 12192000, 6858000

MAIN, REL, PML = 'http://schemas.openxmlformats.org/drawingml/2006/main', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'http://schemas.openxmlformats.org/presentationml/2006/main'
WE, KIND = 'http://schemas.microsoft.com/office/webextensions/webextension/2010/11', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
NS = f'xmlns:a="{MAIN}" xmlns:r="{REL}" xmlns:p="{PML}"'
TREE = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
parts, types = {}, []


def put(name, text, kind=None):
    parts[name] = text if isinstance(text, bytes) else (HEAD + text).encode('utf-8')
    if kind:
        types.append(f'<Override PartName="/{name}" ContentType="{kind}"/>')


def links(name, rows):
    folder_, file = name.rsplit('/', 1)
    put(f'{folder_}/_rels/{file}.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(
        f'<Relationship Id="{i}" Type="{t if t.startswith("http") else KIND + "/" + t}" Target="{to}"/>' for i, t, to in rows) + '</Relationships>')


OOX = 'application/vnd.openxmlformats-officedocument.'
BLACK = '<p:bg><p:bgPr><a:solidFill><a:srgbClr val="17191B"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
for n, (room, _, line) in enumerate(stops, 1):
    picture = Image.open(folder / 'slide' / f'{n:02d}-day.jpg').convert('RGB')
    data = io.BytesIO()
    picture.save(data, 'JPEG', quality=90)
    parts[f'ppt/media/room{n}.jpg'] = data.getvalue()
    label = quoteattr(f'{n}. {room}')
    title = (f'<p:sp><p:nvSpPr><p:cNvPr id="3" name="제목"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
             f'<p:spPr><a:xfrm><a:off x="260000" y="5560000"/><a:ext cx="8000000" cy="700000"/></a:xfrm></p:spPr>'
             f'<p:txBody><a:bodyPr anchor="b"/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR" sz="2600" b="1"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:rPr><a:t>{escape(room)}</a:t></a:r></a:p></p:txBody></p:sp>')
    photo = lambda i, tag: (f'<p:pic><p:nvPicPr><p:cNvPr id="{i}" name={tag} descr={quoteattr(line)}/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
                            f'<p:blipFill><a:blip r:embed="rId3"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{W}" cy="{H}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
    frame = (f'<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:we="{WE}" xmlns:pca="http://schemas.microsoft.com/office/powerpoint/2013/contentapp" Requires="we pca">'
             f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="4" name={label}/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
             f'<p:xfrm><a:off x="0" y="0"/><a:ext cx="{W}" cy="{H}"/></p:xfrm><a:graphic><a:graphicData uri="{WE}"><we:webextensionref r:id="rId2"/></a:graphicData></a:graphic></p:graphicFrame>'
             f'</mc:Choice><mc:Fallback>{photo(4, label)}</mc:Fallback></mc:AlternateContent>')
    put(f'ppt/slides/slide{n}.xml', f'<p:sld {NS}><p:cSld name={label}>{BLACK}<p:spTree>{TREE}{title}{frame}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>', OOX + 'presentationml.slide+xml')
    links(f'ppt/slides/slide{n}.xml', [('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'http://schemas.microsoft.com/office/2011/relationships/webextension', f'../webextensions/webextension{n}.xml'), ('rId3', 'image', f'../media/room{n}.jpg')])
    own = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{address}#{n}'))
    put(f'ppt/webextensions/webextension{n}.xml', f'<we:webextension xmlns:we="{WE}" id="{{{own}}}"><we:reference id="{guid}" version="1.0.0.0" store="developer" storeType="Registry"/><we:alternateReferences/>'
        f'<we:properties><we:property name="leg" value="{n}"/></we:properties><we:bindings/><we:snapshot xmlns:r="{REL}" r:embed="rId1"/></we:webextension>', 'application/vnd.ms-office.webextension+xml')
    links(f'ppt/webextensions/webextension{n}.xml', [('rId1', 'image', f'../media/room{n}.jpg')])

# One master with one layout is all that the file needs.
MAP = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
HOLD = ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="제목"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="260000" y="5560000"/><a:ext cx="8000000" cy="700000"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr anchor="b"/><a:lstStyle/><a:p><a:r><a:rPr lang="ko-KR"/><a:t>방 이름</a:t></a:r></a:p></p:txBody></p:sp>')
put('ppt/slideLayouts/slideLayout1.xml', f'<p:sldLayout {NS} type="titleOnly" preserve="1"><p:cSld name="집 화면"><p:spTree>{TREE}{HOLD}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>', OOX + 'presentationml.slideLayout+xml')
links('ppt/slideLayouts/slideLayout1.xml', [('rId1', 'slideMaster', '../slideMasters/slideMaster1.xml')])
text = '<a:lvl1pPr algn="l"><a:defRPr sz="{0}"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/></a:defRPr></a:lvl1pPr>'
put('ppt/slideMasters/slideMaster1.xml', f'<p:sldMaster {NS}><p:cSld>{BLACK}<p:spTree>{TREE}{HOLD}</p:spTree></p:cSld>{MAP}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
    f'<p:txStyles><p:titleStyle>{text.format(2600)}</p:titleStyle><p:bodyStyle>{text.format(1800)}</p:bodyStyle><p:otherStyle>{text.format(1800)}</p:otherStyle></p:txStyles></p:sldMaster>', OOX + 'presentationml.slideMaster+xml')
links('ppt/slideMasters/slideMaster1.xml', [('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'theme', '../theme/theme1.xml')])
tint = ''.join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in dict(dk1='17191B', lt1='FFFFFF', dk2='23352F', lt2='F3F0E9', accent1='B98A5A', accent2='8A4A3C', accent3='6F8270', accent4='5A6A78', accent5='C9B79C', accent6='3A3F42', hlink='B98A5A', folHlink='8A4A3C').items())
font = '<a:latin typeface="Malgun Gothic"/><a:ea typeface="맑은 고딕"/><a:cs typeface=""/>'
fill, line_ = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>', '<a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
put('ppt/theme/theme1.xml', f'<a:theme xmlns:a="{MAIN}" name="깊은마당집"><a:themeElements><a:clrScheme name="깊은마당집">{tint}</a:clrScheme><a:fontScheme name="맑은 고딕"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme>'
    f'<a:fmtScheme name="기본"><a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>{line_ * 3}</a:lnStyleLst><a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst><a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>',
    OOX + 'theme+xml')
ids = ''.join(f'<p:sldId id="{255 + n}" r:id="rId{n + 1}"/>' for n in range(1, len(stops) + 1))
put('ppt/presentation.xml', f'<p:presentation {NS} saveSubsetFonts="1"><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="{W}" cy="{H}"/><p:notesSz cx="{H}" cy="9144000"/></p:presentation>',
    OOX + 'presentationml.presentation.main+xml')
links('ppt/presentation.xml', [('rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'), *[(f'rId{n + 1}', 'slide', f'slides/slide{n}.xml') for n in range(1, len(stops) + 1)], ('rId90', 'theme', 'theme/theme1.xml')])
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
put('docProps/core.xml', '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
    f'<dc:title>{NAME}</dc:title><dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>', 'application/vnd.openxmlformats-package.core-properties+xml')
parts['_rels/.rels'] = (HEAD + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                        f'<Relationship Id="rId1" Type="{KIND}/officeDocument" Target="ppt/presentation.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>').encode()
parts['[Content_Types].xml'] = (HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                                '<Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/>' + ''.join(types) + '</Types>').encode()
for name, data in parts.items():
    if name.endswith(('.xml', '.rels')):
        ET.fromstring(data)
deck = out / f'{NAME}.pptx'
with zipfile.ZipFile(deck, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in sorted(parts, key=lambda k: (k != '[Content_Types].xml', k != '_rels/.rels', k)):
        z.writestr(name, parts[name])

manifest = f'''<?xml version="1.0" encoding="UTF-8"?>
<OfficeApp xmlns="http://schemas.microsoft.com/office/appforoffice/1.1" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:type="ContentApp">
  <Id>{guid}</Id>
  <Version>1.0.0.0</Version>
  <ProviderName>깊은마당집</ProviderName>
  <DefaultLocale>ko-KR</DefaultLocale>
  <DisplayName DefaultValue="{NAME}"/>
  <Description DefaultValue="슬라이드를 넘길 때마다 드론이 다음 방으로 날아가 보여 줍니다."/>
  <IconUrl DefaultValue="{site}/slide/icon-32.png"/>
  <HighResolutionIconUrl DefaultValue="{site}/slide/icon-64.png"/>
  <SupportUrl DefaultValue="{site}/"/>
  <Hosts><Host Name="Presentation"/></Hosts>
  <DefaultSettings>
    <SourceLocation DefaultValue="{address}"/>
    <RequestedWidth>960</RequestedWidth>
    <RequestedHeight>540</RequestedHeight>
  </DefaultSettings>
  <Permissions>ReadDocument</Permissions>
  <AllowSnapshot>true</AllowSnapshot>
</OfficeApp>
'''
ET.fromstring(manifest.encode('utf-8'))
(out / 'addin').mkdir(exist_ok=True)
(out / 'addin' / 'manifest.xml').write_text(manifest, 'utf-8')
for f in ('1. 애드인 설치.cmd', '애드인 제거.cmd', '사용안내.txt'):
    body = (here / f).read_text('utf-8').replace('{GUID}', guid).replace('\n', '\r\n').encode('utf-8')
    (out / f).write_bytes(body if f.endswith('.cmd') else b'\xef\xbb\xbf' + body)
for size in (32, 64):  # a court among dark walls
    i = Image.new('RGB', (size * 4, size * 4), '#23282b')
    d = ImageDraw.Draw(i)
    u = size * 4 / 16
    d.rectangle((3 * u, 3 * u, 13 * u, 13 * u), outline='#e9e2d4', width=int(u * 1.3))
    d.rectangle((7 * u, 7 * u, 13 * u, 13 * u), fill='#b98a5a')
    i.resize((size, size), Image.LANCZOS).save(folder / 'slide' / f'icon-{size}.png')
print('made', deck, round(deck.stat().st_size / 1e6, 1), 'MB,', len(stops), 'slides; manifest', guid)
