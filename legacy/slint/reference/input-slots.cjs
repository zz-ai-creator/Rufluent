const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright-core');
const icons=process.argv.includes('--icons');
const dir=path.resolve(__dirname,icons?'../.local/input-icons':'../.local/input-slots');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'input-slots.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function main(){
 const browser=await chromium.launch({channel:'chrome'});
 const cases=[];
 try{
  const page=await browser.newPage({viewport:{width:720,height:180}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true])for(const appearance of ['outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow'])for(const disabled of [false,true]){
   const c={id:cases.length,icons,scheme,rtl,appearance,disabled};
   c.widths=await page.evaluate(o=>{
    show({...o,auto:true});
    return Array.from(document.querySelectorAll('.fui-Input'),el=>el.getBoundingClientRect().width);
   },c);
   c.rows=await page.evaluate(o=>{
    show(o);
    return Array.from(document.querySelectorAll('.fui-Input'),el=>{
     const root=el.getBoundingClientRect(),input=el.querySelector('input'),r=input.getBoundingClientRect(),s=getComputedStyle(input);
     const slot=name=>{
      const node=el.querySelector('.fui-Input__content'+name);
      if(!node)return null;
      const b=node.getBoundingClientRect();
      return [b.left-root.left,b.width,b.top-root.top,b.height,getComputedStyle(node).color];
     };
     return [r.left-root.left+parseFloat(s.paddingLeft),r.right-root.left-parseFloat(s.paddingRight),slot('Before'),slot('After')];
    });
   },c);
   if(c.rows.length!==9)throw Error('Missing input');
   await page.screenshot({path:path.join(dir,'react-'+c.id+'.png')});
   cases.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'cases.json'),JSON.stringify(cases));
 console.log(cases.length,'React input slot frames');
}
main().catch(e=>{console.error(e);process.exitCode=1});
