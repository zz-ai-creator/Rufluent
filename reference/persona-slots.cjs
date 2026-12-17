const path = require('node:path'), fs = require('node:fs'), assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint = require('slint-ui');
const dir=path.resolve(__dirname,'../.local/persona-slots');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'persona-slots.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const items=[];
for(const reverse of [false,true]) for(const compact of [false,true]) for(let rows=0;rows<8;rows++)
 for(let ordinal=0;ordinal<6;ordinal++) for(let pos=0;pos<6;pos++) items.push({reverse,compact,rows,ordinal,pos});
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 let boxes;
 try {
  const page=await browser.newPage();
  await page.setContent('<body><div id="root"></div>');
  await page.addScriptTag({content:code});
  await page.evaluate(data=>window.show(data),items);
  await page.waitForFunction(n=>document.querySelectorAll('.fui-Persona').length===n,items.length,{timeout:5000});
  boxes=await page.locator('.fui-Persona').evaluateAll(nodes=>nodes.map((n,i)=>{
    const rect=n.getBoundingClientRect();
    // React renders the coin last for textPosition="before".
    const children=Array.from(n.children);
    if(i%3===1) children.unshift(children.pop());
    return [rect.height,...children.flatMap(el=>{
      const b=el.getBoundingClientRect();
      return [b.left-rect.left,b.top-rect.top,b.width,b.height];
    })];
  }));
  const keyboard=await page.evaluate(()=>{
    const card=Array.from(document.querySelectorAll('.fui-Persona')).find(n=>n.querySelectorAll('button').length===2);
    window.presses=[];
    card.addEventListener('click', event=>window.presses.push(event.target.textContent));
    card.querySelector('button').focus();
    return card.querySelectorAll('button').length;
  });
  assert.equal(keyboard,2);
  for(const key of ['Enter','Tab','Space']) await page.keyboard.press(key);
  assert.deepEqual(await page.evaluate(()=>window.presses),['Ada Lovelace','Contact']);
 } finally {await browser.close();}
 const {SlotGallery}=slint.loadFile(path.resolve(__dirname,'../gallery/only-persona-slots.slint'),{style:'fluent'});
 const ui=new SlotGallery();
 const result=items.map((item,i)=>{
  Object.assign(ui,item);
  const expected=boxes[i];
  const coordinates=Array.from(ui.coordinates);
  assert.equal(coordinates.length,20);
  const actual=[ui.total,...coordinates.slice(0,8)];
  for(let row=0;row<3;row++) if(item.rows & (1<<row)){
   actual.push(...coordinates.slice(8+4*row,12+4*row));
  }
  assert.equal(actual.length,expected.length);
  return {item,expected,actual,pass:expected.every((x,k)=>Math.abs(x-actual[k])<0.1)};
 });
 fs.writeFileSync(path.join(dir,'geometry.json'),JSON.stringify(result,null,2));
 const failures=result.filter(r=>!r.pass);
 console.log(result.length,'Persona slot layouts, mismatches',failures.length);
 if(failures.length) console.log(failures.slice(0,2));
 assert.equal(failures.length,0);
})().catch(err=>{console.error(err);process.exitCode=1;});
