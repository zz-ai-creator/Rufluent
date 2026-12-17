const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict'),{chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/text-fields');
const tests=require('../tools/utf8.cjs').json(path.join(dir,'tests.json'));
assert.equal(tests.length,18);
const pairs=tests.map(c=>['react','native'].map(engine=>'data:image/png;base64,'+fs.readFileSync(path.join(dir,engine+'-'+c.id+'.png')).toString('base64')));
const file=path.join(dir,'textarea.html');
fs.writeFileSync(file,`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rufluent · Textarea</title>
<style>
body{margin:auto;padding:24px;max-width:960px;font:14px "Segoe UI","Microsoft YaHei UI",sans-serif;color:#242424}
h1{font-size:24px;margin:0 0 8px}p{color:#555;line-height:1.6}nav{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:18px 0}
select,button{font:inherit;background:white;border:1px solid #ccc;border-radius:4px;padding:6px 10px}button[aria-pressed=true]{color:white;background:#0f6cbd;border-color:#0f6cbd}
img{display:block;width:100%;height:auto}small{display:block;color:#555;margin:12px 0}
</style><h1>Text area · Textarea</h1>
<p>Switch renderer to compare the same screenshots. Press Space to switch.</p>
<nav><select id="theme" aria-label="Theme"></select><label><input type="checkbox" id="reverse">Right to left</label>
<button id="web">Fluent UI React v9</button><button id="native">Rufluent · Slint</button></nav>
<small>Left to right, outline, Dark fill, Light fill, Dark fill with shadow, Light fill with shadow.</small>
<img width="960" height="600" alt="Three sizes per theme, placeholder, disabled and error states">
<small>Windows · 100% Scale · Original 960 × 600 · Static screenshots, editing unavailable</small>
<script>
const images=${JSON.stringify(pairs)};
const theme=document.querySelector('#theme'), reverse=document.querySelector('#reverse'), img=document.querySelector('img');
const buttons=[...document.querySelectorAll('button')];
for(const label of ['Web Light','Web Dark','Teams Light','Teams Dark','Teams v2.1 Light','Teams v2.1 Dark','Teams High contrast','Studio','Studio Ocean'])theme.add(new Option(label));
let mode=1;
function update(){
 img.src=images[theme.selectedIndex*2+Number(reverse.checked)][mode];
 buttons.forEach((button,i)=>button.setAttribute('aria-pressed',i===mode));
}
buttons.forEach((button,i)=>button.onclick=()=>{mode=i;update()});
theme.onchange=reverse.onchange=update;
document.onkeydown=e=>{if(e.code==='Space'&&!e.repeat&&!e.target.matches('input,select')){e.preventDefault();mode=1-mode;update()}};
update();
</script></html>`,'utf8');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.goto(pathToFileURL(file).href);
  const count=await p.evaluate(async()=>{
   const seen=new Set();
   for(let i=0;i<9;i++){
    theme.selectedIndex=i;
    for(let j=0;j<2;j++){
     reverse.click();
     for(const b of buttons){b.click();await img.decode();if(img.naturalWidth!==960||img.naturalHeight!==600)throw Error('Size');seen.add(img.src)}
    }
   }
   return seen.size;
  });
  console.log('36 decoded screenshots, distinct images',count);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
