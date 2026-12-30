const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{contents:fs.readFileSync('gallery-groups.jsx','utf8'),loader:'jsx',resolveDir:process.cwd()},bundle:true,write:false}).outputFiles[0].text
async function run(){
  const root=fs.mkdtempSync('../../target/rust/gallery-groups-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({locale:'en-US',viewport:{width:600,height:800},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#views')
      const cdp=await page.context().newCDPSession(page)
      for(const [id,keys] of [
        ['rest',[]],['tabs',['Tab','ArrowRight','Enter','Tab','ArrowDown']],
        ['open',['Tab','Tab','Enter']],['files',['clickTeam']],
        ['bookmarks',['ArrowRight','ArrowDown','ArrowLeft','ArrowLeft','Tab','ArrowRight']],
        ['flat',['ArrowRight','ArrowDown','Tab','ArrowRight']]
      ]){
        for(const k of keys){
          if(k==='clickTeam')await page.click('#files',{position:{x:48,y:26}})
          else await page.keyboard.press(k)
          await settle(page)
        }
        const path=root+'/'+key+'-'+id
        const hashes=await capture(page,path+'.png',{store:root+'/frames'})
        const cells=await page.evaluate(()=>{
          function box(n){const {x,y,width,height}=n.getBoundingClientRect();return [x,y,width,height]}
          return Object.fromEntries(['views','period','checklist','files','bookmarks','flat'].map(name=>{
            const root=document.getElementById(name)
            const items=[...root.querySelectorAll('[role=tab],button,[role=treeitem]')].filter(n=>n.offsetHeight)
            return [name,{box:box(root),label:root.getAttribute('aria-label'),items:items.map(n=>({
              box:box(n),text:n.innerText,focus:n===document.activeElement,
              disabled:!!n.disabled||n.getAttribute('aria-disabled')==='true',
              selected:n.getAttribute('aria-selected'),expanded:n.getAttribute('aria-expanded')
            }))}]
          }))
        })
        const {root:doc}=await cdp.send('DOM.getDocument')
        const tree=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored)
        const ax=tree.map(n=>[n.role.value,n.name?.value])
        const byId=new Map(tree.map(n=>[n.backendDOMNodeId,[n.role.value,n.name?.value]]))
        for(const [name,cell] of Object.entries(cells)){
          const selector='#'+name+' :is([role=tab],button,[role=treeitem])'
          const {nodeIds}=await cdp.send('DOM.querySelectorAll',{nodeId:doc.nodeId,selector})
          let count=0
          for(const nodeId of nodeIds){
            const {node}=await cdp.send('DOM.describeNode',{nodeId})
            const pair=byId.get(node.backendNodeId)
            if(pair)cell.items[count++].ax=pair
          }
          assert.equal(count,cell.items.length)
        }
        fs.writeFileSync(path+'.json',JSON.stringify({key,id,scale,version,browser:browser.version(),hashes,cells,ax}))
        console.log(key,id,await page.evaluate(()=>document.activeElement.innerText.slice(0,18)))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
