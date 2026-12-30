const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['themes.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const out=fs.mkdtempSync('../../target/rust/providers-web-')
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:560,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><style>body{margin:0}.row{height:48px;padding:0 16px;display:flex;gap:12px;align-items:center}.swatch{width:32px;height:24px;background:var(--colorBrandBackground)}.row>span{width:64px}</style><div id="app"></div>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.row')
      for(const action of [null,[225,216],[322,72],[64,456],[64,456]]){
        if(action)await page.mouse.click(...action)
        const shot=key+'-'+states.length+'.png'
        const frames=await capture(page,out+'/'+shot,{store:out+'/frames'})
        const data=await page.evaluate(()=>({
          focus:document.activeElement===document.body?null:document.activeElement.textContent,
          boxes:[...document.querySelectorAll('.row, .row>span, .swatch, button')].map(n=>{
            const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n)
            return {x,y,width,height,part:n.matches('button')?'button':n.matches('span')?'label':n.className,
              text:n.textContent,disabled:n.disabled,color:s.color,background:s.backgroundColor,stroke:s.borderTopColor}
          })
        }))
        assert.equal(data.boxes.filter(b=>b.part==='button').length,28)
        states.push({action,shot,frames,...data})
      }
      assert.notEqual(states[3].boxes.find(b=>b.text==='Save Active'&&b.part==='button').background,
        states[4].boxes.find(b=>b.text==='Save Active'&&b.part==='button').background)
      fs.writeFileSync(out+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      console.log(key,states.map(s=>s.focus))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
