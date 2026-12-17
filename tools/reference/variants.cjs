const fs=require('node:fs')
const assert=require('node:assert/strict')
const crypto=require('node:crypto')
const {chromium}=require('playwright-core')
const hash=path=>crypto.createHash('sha256').update(fs.readFileSync(path)).digest('hex')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['variants.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
const fixtures={
  smallPlain:{size:"small"},
  mediumPlain:{size:"medium"},
  largePlain:{size:"large"},
  small:{size:'small',icon:true},
  large:{size:'large',appearance:'primary',icon:true},
  constrained:{width:180,label:'Save the current document and continue'},
  cjk:{label:'保存 文書 저장',mode:'自动',language:'zh-CN'},
  rtl:{label:'حفظ',mode:'تلقائي',language:'ar',dir:'rtl'},
  invalid:{invalid:true,affixes:true,label:'42'},
  placeholder:{empty:true},
  readonly:{readOnly:true}
}
const out='../../.local/m10/variants'
fs.mkdirSync(out,{recursive:true})
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),platform:process.platform,
    sources:Object.fromEntries(['package-lock.json','variants.jsx','variants.cjs'].map(name=>[name,hash(name)])),
    fixtures,results:{}}
  try {
    for(const scale of [1,2]) for(const theme of ['light','dark']){
      const page=await browser.newPage({deviceScaleFactor:scale})
      for(const [name,params] of Object.entries(fixtures)){
        const key=[theme,scale,name].join('-')
        const fixture={label:'Save',mode:'Auto',dir:'ltr',language:'en',width:360,size:'medium',theme,...params}
        await page.setViewportSize({width:fixture.width,height:240})
        await page.goto('about:blank')
        await page.setContent('<body style="margin:0"><main></main></body>')
        await page.evaluate(f=>{window.fixture=f},fixture)
        await page.addScriptTag({content:code})
        await page.waitForSelector('select')
        await page.evaluate(()=>document.fonts.ready)
        await page.waitForTimeout(300)
        const data=await page.evaluate(()=>['button','input','select'].map(tag=>{
          const node=document.querySelector(tag)
          const box=tag==='button'?node:node.parentElement
          const {x,y,width,height}=box.getBoundingClientRect()
          const {fontSize,fontWeight,lineHeight,direction}=getComputedStyle(node)
          return {tag,x,y,width,height,fontSize,fontWeight,lineHeight,direction,invalid:node.getAttribute('aria-invalid'),
                  readOnly:node.readOnly,placeholder:node.placeholder,value:node.value}
        }))
        assert(data.every(c=>c.direction===fixture.dir))
        if(params.invalid) assert(data.slice(1).every(c=>c.invalid==='true'))
        const path=out+'/'+key+'.png'
        await page.screenshot({path,fullPage:true})
        await page.keyboard.press('Tab')
        await page.keyboard.press('Enter')
        await page.keyboard.press('Space')
        await page.keyboard.press('Tab')
        await page.keyboard.press('Control+a')
        await page.keyboard.press('x')
        await page.keyboard.press('Control+z')
        await page.keyboard.press('Tab')
        await page.keyboard.press('ArrowDown')
        const trace=await page.evaluate(()=>({events:window.events,focus:document.activeElement.tagName,
          name:document.querySelector('input').value,mode:document.querySelector('select').value}))
        assert.deepEqual(trace.events.slice(0,2),['pressed','pressed'])
        assert.equal(trace.events.filter(x=>x==='pressed').length,2)
        assert.equal(trace.name,fixture.empty?'':fixture.label)
        assert.equal(trace.mode,'Manual')
        assert.equal(trace.focus,'SELECT')
        if(params.readOnly) assert.equal(trace.events.length,3)
        else assert.deepEqual(trace.events.slice(2,4),[['change','x'],['change',trace.name]])
        report.results[key]={scale,theme,fixture:name,geometry:data,trace,image:hash(path)}
      }
      await page.close()
    }
    fs.writeFileSync('../../catalog/react-variants.json',JSON.stringify(report,null,2)+'\n')
    console.log(Object.keys(report.results).length+' React fixtures verified')
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
