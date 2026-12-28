"""Offline schematic and print page. The seven SVGs come directly from the editor."""
from pathlib import Path
import base64
root=Path(__file__).resolve().parents[1]
folder=root/'reports'
html="""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>StillFrame F · 电路原理图</title>
<style>
*{box-sizing:border-box}html{scroll-padding-top:78px}body{margin:0;background:#ecefe9;color:#172d37;font:15px/1.4 system-ui,'Microsoft YaHei',sans-serif}
nav{background:#102d38;color:white;position:sticky;top:0;display:flex;align-items:center;padding:.95rem 3vw;gap:1.25rem;z-index:5;flex-wrap:wrap}b{font:700 18px Consolas,monospace;letter-spacing:.09em;margin-right:auto}b span{font-weight:400;color:#7ad4c0}
a,button{color:inherit;font:inherit;text-decoration:none;border:0;background:none;cursor:pointer}nav a:hover,button:hover{color:#81e3c5}button{border:1px solid #658089;border-radius:4px;padding:.24em .67em}
main{width:96%;max-width:1800px;margin:auto}section{margin:28px auto 60px}h1{font-size:20px;font-weight:600;letter-spacing:.02em}h1 span{color:#087564;font:700 17px Consolas,monospace;margin-right:1em}img{width:100%;height:auto;display:block;background:white;box-shadow:0 2px 8px #203a4522;cursor:zoom-in}main.zoom{width:160%;max-width:none}main.zoom img{cursor:zoom-out}
@media(max-width:850px){nav{gap:.6em;font-size:13px}b{width:100%}html{scroll-padding-top:126px}main.zoom{width:280%}}
@page{size:A3 landscape;margin:6mm}
@media print{html,body,section,main,main.zoom{margin:0;padding:0;width:100%;max-width:none;background:white}nav,h1{display:none}section:not(:last-child){break-after:page}img{box-shadow:none;width:100%;max-height:284mm;object-fit:contain}}
</style><nav><b>STILLFRAME <span>/ F</span></b><a href="#s1">01 主控</a><a href="#s2">02 电源</a><a href="#s3">03 接口</a><a href="#s4">04 显示</a><a href="#s5">05 操作</a><a href="#s6">06 音频</a><a href="#s7">07 背光</a><button onclick="zoom()">放大 / 还原</button><button onclick="print()">打印 A3</button></nav><main>"""
for n,label in enumerate(['主控、时钟与参考电压','5 V 输入与四路电源','启动卡、扩展与调试','5 英寸 RGB 显示与 GT911 触控','时钟、按键和 Wi-Fi 扩展','单声道音频与扬声器','USB-C、恒流背光与光感'],1):
    svg=(folder/f'schematic-0{n}.svg').read_bytes().replace(b'fill="url(#gridPattern)"',b'fill="#fff"')
    data=base64.b64encode(svg).decode()
    html+=f'<section id="s{n}"><h1><span>0{n} / 07</span>{label}</h1><img alt="{label}" src="data:image/svg+xml;base64,{data}" onclick="zoom(event)"></section>'
html+='''</main><script>function zoom(e){const m=document.querySelector("main"),img=e?.target;let x,y;if(img){let r=img.getBoundingClientRect();x=(e.clientX-r.left)/r.width;y=(e.clientY-r.top)/r.height}m.classList.toggle("zoom");if(img){let r=img.getBoundingClientRect();window.scrollBy(r.left+x*r.width-e.clientX,r.top+y*r.height-e.clientY)}else window.scrollTo(0,scrollY)}</script></html>'''
(folder/'schematic.html').write_text(html,encoding='utf8')
