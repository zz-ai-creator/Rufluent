const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const contexts=process.argv.includes('--providers')
const cellActions=process.argv.includes('--actions')
const sorting=process.argv.includes('--sort')
const avatars=process.argv.includes('--avatars')
const layout=avatars||process.argv.includes('--layout')
assert(process.argv.length===(contexts||sorting||layout||cellActions?3:2))
const entry=contexts?'table_contexts.jsx':cellActions?'table_actions.jsx':layout?'table_layout.jsx':sorting?'table_sort.jsx':'tables.jsx'
const code=require('esbuild').buildSync({entryPoints:[entry],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const out=fs.mkdtempSync('../../target/rust/'+(contexts?'table-contexts-web-':cellActions?'cell-actions-web-':avatars?'cell-avatars-web-':layout?'table-layout-web-':sorting?'table-sort-':'tables-web-'))
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[],errors=[]
      const page=await browser.newPage({viewport:{width:640,height:480},deviceScaleFactor:scale,reducedMotion:'reduce'})
      page.on('pageerror',e=>errors.push(e.message))
      await page.setContent('<!doctype html><style>body{margin:0}.files{display:flex;flex-direction:column;gap:16px;padding:16px;height:480px;box-sizing:border-box}</style><div id="app"></div>')
      await page.evaluate(([d,a])=>{window.dark=d;window.avatars=a},[theme==='dark',avatars])
      await page.addScriptTag({content:code})
      await page.waitForSelector('tbody td')
      const cdp=await page.context().newCDPSession(page)
      const actions=cellActions?[null,[52,70],[600,70],{click:[600,70]},[52,118],[632,466],
        'Tab','Shift+Tab','Enter','Space','Tab','Enter','Tab',[600,115],{click:[600,115]},[632,466]]:sorting?[null,'Tab','Enter','Space','Tab','Enter','Shift+Tab','Tab','Tab',
        [85,34],{click:[85,34]},{click:[260,34]},{click:[500,34]},[632,466]]:
        [null,[85,76],[256,117],[632,466],332,640]
      for(const action of actions){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(typeof action==='string')await page.keyboard.press(action)
        else if(action?.click)await page.mouse.click(...action.click)
        else if(action)await page.setViewportSize({width:action,height:480})
        const shot=key+'-'+states.length+'.png'
        const frames=await capture(page,out+'/'+shot,{store:out+'/frames'})
        const boxes=await page.evaluate(()=>[...document.querySelectorAll('table,thead,tbody,tr,th,td')].map(n=>{
          const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n)
          return {tag:n.localName,x,y,width,height,text:n.textContent,sort:n.getAttribute('aria-sort'),scope:n.scope,label:n.getAttribute('aria-label'),
            display:s.display,layout:s.tableLayout,collapse:s.borderCollapse,background:s.backgroundColor,
            stroke:s.borderBottomColor,border:s.borderBottomWidth,font:s.fontSize,hover:n.matches(':hover')}
        }))
        assert.equal(boxes.length,sorting||cellActions?15:45)
        const tables=boxes.filter(b=>b.tag==='table')
        assert(tables.every(b=>b.layout==='fixed'&&b.collapse==='collapse'))
        assert.equal(boxes.filter(b=>b.scope==='col').length,sorting||cellActions?3:9)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['table','rowgroup','row','columnheader','cell','button'].includes(n.role.value))
          .map(n=>({role:n.role.value,name:n.name?.value}))
        for(const [role,count] of Object.entries(sorting||cellActions?{table:1,row:3,columnheader:3,cell:6,button:2}:{table:3,row:9,columnheader:9,cell:18}))
          assert.equal(ax.filter(n=>n.role===role).length,count,role)
        const focus=await page.evaluate(()=>document.activeElement===document.body?null:document.activeElement.textContent)
        const controls=await page.evaluate(()=>Array.from(document.querySelectorAll('th [role=button],th svg'),n=>{
          const {x,y,width,height}=n.getBoundingClientRect()
          return {tag:n.localName,x,y,width,height,text:n.textContent,path:n.querySelector('path')?.getAttribute('d')}
        }))
        const parts=layout?await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-TableCellLayout,.fui-TableCellLayout__media,.fui-TableCellLayout__main,.fui-TableCellLayout__description'),n=>{
          const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n)
          return {tag:n.classList[0],x,y,width,height,font:s.fontSize,weight:s.fontWeight,overflow:n.scrollWidth>n.clientWidth}
        })):[]
        if(layout&&!avatars){
          assert.equal(parts.filter(b=>b.tag==='fui-TableCellLayout').length,18)
          assert.deepEqual(parts.filter(b=>b.tag==='fui-TableCellLayout__media').map(b=>b.width),
            [24,20,24,20,24,20,24,20,24,16,24,16])
          assert.equal(parts.filter(b=>b.tag==='fui-TableCellLayout__main'&&b.overflow).length,action===332?3:0)
        }
        if(avatars){
          const icons=await page.evaluate(()=>Array.from(document.querySelectorAll('.fui-Avatar'),n=>{
            const {x,y,width,height}=n.getBoundingClientRect()
            return {tag:'avatar',x,y,width,height,label:n.getAttribute('aria-label')}
          }))
          assert.deepEqual(icons.map(i=>i.width),[32,16,24,16,20,16])
          parts.push(...icons)
        }
        const extra=cellActions?await page.evaluate(()=>({
          log:document.querySelector('#history').textContent,
          items:Array.from(document.querySelectorAll('.fui-TableCellActions,td button'),n=>{
            const {x,y,width,height}=n.getBoundingClientRect()
            return {tag:n.localName,x,y,width,height,opacity:getComputedStyle(n).opacity,text:n.textContent}
          })
        })):{}
        states.push({action,shot,frames,boxes,ax,focus,controls,...(layout?{parts}:{}),...extra})
      }
      if(cellActions)assert.equal(states.at(-1).log,'History PPPSS.')
      if(!sorting&&!cellActions)assert.deepEqual(states[0].frames,states.at(-1).frames)
      assert.deepEqual(errors,[])
      fs.writeFileSync(out+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      console.log(key,states[0].boxes.filter(b=>b.tag==='table').map(b=>b.height))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
