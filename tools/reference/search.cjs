const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['search.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/search-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:320,height:336},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flag=>window.dark=flag,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input[type=search]')
      const cdp=await page.context().newCDPSession(page)
      await page.evaluate(()=>{
        for(const node of document.querySelectorAll('input'))
          for(const type of ['input','change','search'])
            node.addEventListener(type,e=>window.trace.push(['DOM',node.getAttribute('aria-label'),e.type,node.value]))
      })
      const states=[]
      for(const action of ['start','Tab','a','Enter','Escape','Escape','b','clear','Tab','Escape','Tab','c','Tab','Tab']){
        if(action==='clear') await page.locator('.fui-SearchBox').filter({has:page.locator('input[aria-label="Files"]')}).getByRole('button',{name:'clear'}).click({timeout:2500})
        else if(action!=='start') await page.keyboard.press(action)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const sample=await page.evaluate(()=>{
          function box(node){
            const {x,y,width,height}=node.getBoundingClientRect()
            const style=getComputedStyle(node)
            return {x,y,width,height,color:style.color,background:style.backgroundColor,
              padding:style.padding,gap:style.gap,font:style.fontSize,border:style.borderColor}
          }
          return {trace:window.trace,fields:Array.from(document.querySelectorAll('input'),el=>({
            name:el.getAttribute('aria-label'),value:el.value,focus:document.activeElement===el,
            disabled:el.disabled,readOnly:el.readOnly,root:box(el.parentElement),editor:box(el),
            icons:Array.from(el.parentElement.querySelectorAll('svg'),box).filter(b=>b.width)
          }))}
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['searchbox','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name.value,...Object.fromEntries(n.properties.map(p=>[p.name,p.value.value]))
        }))
        assert.equal(ax.filter(n=>n.role==='searchbox').length,6)
        states.push({action,hashes,ax,...sample})
      }
      const first=states.map(s=>s.fields[0])
      assert.deepEqual(first.slice(0,8).map(n=>n.value),['','','a','a','','','b',''])
      assert.deepEqual(states.map(s=>s.fields.find(n=>n.focus)?.name),
        [undefined,...Array(7).fill('Files'),'Locked','Locked','Notes','Notes','People','Issues'])
      assert(states.every(s=>s.fields[2].value==='Report' && s.ax.filter(n=>n.role==='button'&&n.name==='clear').length===6))
      assert.deepEqual(states.at(-1).trace,[
        ['DOM','Files','input','a'],['react','Files','change','a'],
        ['DOM','Files','change','a'],['DOM','Files','search','a'],
        ['DOM','Files','input',''],['react','Files','change',''],['DOM','Files','search',''],
        ['DOM','Files','input','b'],['react','Files','change','b'],
        ['DOM','Files','change','b'],['react','Files','click',''],
        ['DOM','Notes','input','c'],['react','Notes','change','c'],['DOM','Notes','change','c']
      ])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,states}))
      console.log(key,states.length)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
