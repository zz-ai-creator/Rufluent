const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const bundle=require('esbuild').buildSync({entryPoints:['drawers.jsx'],bundle:true,write:false}).outputFiles[0].text
const cases={
  start:{},end:{position:'end',size:'medium',separator:true},bottom:{position:'bottom',separator:true},
  large:{size:'large'},full:{size:'full',plain:true},rtl:{rtl:true,separator:true}
}
async function run(){
  const out=fs.mkdtempSync('../../target/rust/drawers-web-')
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:1040,height:640},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:bundle})
      const states=[]
      async function record(name,action){
        const frames=await capture(page,out+'/'+key+'-'+name+'.png',{store:out+'/frames'})
        const data=await page.evaluate(()=>{
          const nodes=[...document.querySelectorAll('.fui-InlineDrawer,.fui-DrawerHeader,nav,.fui-DrawerHeaderTitle,h2,.fui-DrawerBody,.fui-DrawerBody>div,.fui-DrawerFooter,button')]
          const rows=nodes.map(n=>{
            const {x,y,width,height}=n.getBoundingClientRect(),c=getComputedStyle(n)
            return {tag:n.localName,part:n.classList[0]||n.localName,text:n.textContent,x,y,width,height,
              color:c.color,fill:c.backgroundColor,font:c.font,padding:c.padding,margin:c.margin,gap:c.gap,
              border:[c.borderTop,c.borderRight,c.borderBottom,c.borderLeft]}
          })
          return {rows,focus:document.activeElement===document.body?null:document.activeElement.textContent}
        })
        states.push({name,action,frames,...data})
      }
      for(const [id,props] of Object.entries(cases)){
        await page.evaluate(([id,props])=>window.sample(id,props),[id,props])
        await record(id,null)
        if(id!=='start')continue
        for(const [name,button] of [['saved','Save'],['reset','Reset'],['closed','Close'],['reopened','Open'],['cancelled','Cancel']]){
          const target=page.getByRole('button',{name:button,exact:true})
          const b=await target.boundingBox()
          const clickAt=[Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)]
          await page.mouse.click(...clickAt)
          await record(name,{clickAt})
          const closed=name==='closed'||name==='cancelled'
          assert.equal(await page.locator('.fui-InlineDrawer').count(),closed?0:1)
          if(!closed)assert.equal(await page.locator('.fui-DrawerBody').textContent(),name==='saved'?'Saved 1':'Saved 0')
          if(name==='reopened'){
            const point=()=>page.evaluate(([x,y])=>{
              const button=document.elementFromPoint(x,y)?.closest('button')
              return [button?.textContent,button?.matches(':hover')]
            },clickAt)
            assert.deepEqual(await point(),['Reset',false])
            await page.mouse.move(...clickAt)
            await record('stationaryMove',{pointerMove:clickAt})
            assert.deepEqual(await point(),['Reset',true])
          }
        }
        await page.mouse.move(0,0)
      }
      fs.writeFileSync(out+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),cases,states},null,2))
      await page.close()
      console.log(key,states.length)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
