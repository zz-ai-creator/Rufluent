const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tree_direction.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport={width:1024,height:480}

async function measure(page,key,root){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('button')
  const cdp=await page.context().newCDPSession(page)
  await page.keyboard.press('Tab')
  const states=[]
  for(let i=0;i<3;i++){
    if(i)await page.keyboard.press('Enter')
    const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
    const state=await page.evaluate(()=>{
      function box(n){
        const {x,y,width,height}=n.getBoundingClientRect()
        return [x,y,width,height]
      }
      const trees=Array.from(document.querySelectorAll('[role=tree]'),tree=>{
        const rows=Array.from(tree.querySelectorAll('.fui-TreeItemPersonaLayout,.fui-TreeItemLayout'),row=>{
          const css=getComputedStyle(row)
          const base=row.classList.contains('fui-TreeItemLayout')?'TreeItemLayout':'TreeItemPersonaLayout'
          const slot=k=>row.querySelector('.fui-'+base+'__'+k)
          const icon=slot('expandIcon')
          const parts={layout:box(row)}
          const padding={}
          for(const [name,n]of Object.entries({icon,svg:icon?.querySelector('svg'),media:slot('media'),
              avatar:row.querySelector('.fui-Avatar'),main:slot('main'),description:slot('description')})){
            if(!n)continue
            parts[name]=box(n)
            const style=getComputedStyle(n)
            padding[name]=[style.paddingLeft,style.paddingRight].map(parseFloat)
          }
          return {parts,padding,title:slot('main').textContent,description:slot('description')?.textContent,
            indent:[css.paddingLeft,css.paddingRight].map(parseFloat)}
        })
        return {dir:getComputedStyle(tree).direction,box:box(tree),rows}
      })
      return {trees,focus:document.activeElement.textContent,button:box(document.querySelector('button')),
        provider:document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir}
    })
    assert.equal(state.trees.length,3)
    assert.equal(state.focus,'Reverse')
    const {nodes}=await cdp.send('Accessibility.getFullAXTree')
    const ax=nodes.filter(n=>!n.ignored&&['tree','treeitem','button'].includes(n.role.value)).map(n=>{
      const p=Object.fromEntries(n.properties.map(v=>[v.name,v.value.value]))
      return [n.role.value,n.name.value,p.level??null,p.expanded??null,!!p.focused]
    })
    states.push({...state,ax,hashes})
  }
  assert.deepEqual(states[0],states[2])
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/tree-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,locale:'en-US',viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
      try{
        const states=await measure(page,key,root)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
