const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['listbox_direction.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport={width:1024,height:560}

async function measure(page,key,root){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('button')
  const cdp=await page.context().newCDPSession(page)
  const states=[]
  const keys=['Tab','Enter','Enter','Tab','ArrowDown','Tab']
  for(const [i,keyName] of keys.entries()){
    await page.keyboard.press(keyName)
    const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
    const state=await page.evaluate(()=>{
      function box(n){
        const {x,y,width,height}=n.getBoundingClientRect()
        return [x,y,width,height]
      }
      const lists=Array.from(document.querySelectorAll('.fui-Listbox'),list=>{
        const active=document.getElementById(list.getAttribute('aria-activedescendant'))
        const rows=Array.from(list.querySelectorAll('.fui-OptionGroup,.fui-OptionGroup__label,.fui-Option,.fui-Option__checkIcon'),node=>{
          const kind=node.classList[0].slice(4)
          const style=getComputedStyle(node)
          const row={kind,box:box(node),text:node.textContent,align:style.textAlign}
          if(kind==='OptionGroup'){
            const after=getComputedStyle(node,'::after')
            row.divider=after.content!=='none'
            row.border=after.borderBottom
            row.margin=after.marginBottom
          }
          if(kind==='Option'){
            row.disabled=node.getAttribute('aria-disabled')==='true'
            row.value=node.getAttribute('aria-checked')??node.getAttribute('aria-selected')
          }
          return row
        })
        return {box:box(list),dir:getComputedStyle(list).direction,name:list.getAttribute('aria-label'),
          role:list.getAttribute('role'),focus:document.activeElement===list,active:active?.textContent??null,rows}
      })
      return {lists,button:box(document.querySelector('button')),
        provider:document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir}
    })
    assert.equal(state.lists.length,6)
    const {nodes}=await cdp.send('Accessibility.getFullAXTree')
    const ax=nodes.filter(n=>!n.ignored&&['listbox','menu','option','menuitemcheckbox','group','button'].includes(n.role.value)).map(n=>{
      const p=Object.fromEntries(n.properties.map(v=>[v.name,v.value.value]))
      return [n.role.value,n.name.value,!!p.focused,!!p.disabled,p.selected??null,p.checked??null]
    })
    states.push({...state,keyName,ax,hashes})
  }
  assert.deepEqual({...states[0],keyName:keys[2]},states[2])
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/listbox-direction-web-')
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
