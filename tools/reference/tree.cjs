const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tree.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const mode=process.argv[2]||'--medium'
  assert(['--medium','--small','--controlled','--persona','--persona-small','--flat','--flat-small','--single','--multiple','--locked'].includes(mode))
  const selection=['--single','--multiple','--locked'].includes(mode)
  const persona=mode.startsWith('--persona')
  const root=fs.mkdtempSync('../../target/rust/tree-'+mode.slice(2)+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:440,height:persona?560:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(settings=>Object.assign(window,settings),{dark:theme==='dark',mode,persona,selection})
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=treeitem]')
      await settle(page)
      const cdp=await page.context().newCDPSession(page)
      const actions=['start','Tab','Tab','ArrowRight','ArrowRight','ArrowDown','ArrowRight','ArrowRight','ArrowDown',
        'ArrowLeft','ArrowLeft','ArrowLeft','End','Home','Enter','Space','Tab','Shift+Tab']
      const rect=await page.locator('.fui-TreeItemLayout,.fui-TreeItemPersonaLayout').first().boundingBox()
      actions.push([Math.round(rect.x+rect.width/2),Math.round(rect.y+rect.height/2)],'down','up',
        [Math.round(rect.x+12),Math.round(rect.y+rect.height/2)],'down','up',[405,persona?535:395],'ArrowDown','Home')
      if(selection){
        actions.splice(0,actions.length,'start','Tab','Tab','Space','ArrowDown','Space','ArrowDown','ArrowRight','Space','Space','End','Space','Tab','Shift+Tab')
        for(const index of [1,0,5]){
          const box=await page.locator('input').nth(index).boundingBox()
          actions.push([Math.round(box.x+box.width/2),Math.round(box.y+box.height/2)],'down','up')
        }
        actions.push([405,395],'ArrowUp','Home','Tab')
      }
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        const dom=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('[role=tree],[role=treeitem],[role=group],.fui-TreeItemLayout,.fui-TreeItemPersonaLayout')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),style=getComputedStyle(el)
            return {x,y,width,height,role:el.role||'layout',id:el.id,tab:el.tabIndex,focus:el===document.activeElement,
              attrs:Object.fromEntries([...el.attributes].filter(a=>a.name.startsWith('aria-')).map(a=>[a.name,a.value])),
              style:Object.fromEntries(['color','display','backgroundColor','font','padding','margin','gap','minHeight','outline','border','borderRadius','boxShadow'].map(k=>[k,style[k]])),
              path:el.querySelector(':scope > span svg path')?.getAttribute('d')}
          })
          const parts=[...document.querySelectorAll('.fui-TreeItemPersonaLayout__media,.fui-Avatar,.fui-TreeItemPersonaLayout__main,.fui-TreeItemPersonaLayout__description')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(), css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],text:el.textContent,padding:css.padding,font:css.font,color:css.color}
          })
          const selectors=[...document.querySelectorAll('input,.fui-Checkbox__indicator,.fui-Radio__indicator')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height,cls:el.classList[0],tag:el.localName,focus:el===document.activeElement,checked:el.checked,tab:el.tabIndex}
          })
          return {boxes,parts,selectors,history:document.querySelector('#history').textContent,html:document.querySelector('[role=tree]').outerHTML}
        })
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['tree','treeitem','group','button','radio','checkbox'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({action,hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,mode,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
