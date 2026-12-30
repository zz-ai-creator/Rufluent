const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const wrapped = require.main===module && process.argv.includes('--wrapped')
const details = require.main===module && process.argv.includes('--trigger-details')
const resize = require.main===module && process.argv.includes('--child-resize')
const childHeading = require.main===module && process.argv.includes('--child-heading')
const childGroup = childHeading || (require.main===module && process.argv.includes('--child-group'))
const childWrap = resize || childGroup || (require.main===module && process.argv.includes('--child-wrap'))
const viewport = {width:900, height:360}
const code = require('esbuild').buildSync({
  entryPoints:['menu_popup_direction.jsx'], bundle:true, write:false,
}).outputFiles[0].text

async function mount(page, mode, dark, {longChild = childWrap} = {}) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(settings=>Object.assign(window,settings), {dark, wrappedMenu:wrapped, triggerDetails:details, childWrap:longChild, childGroup, childHeading})
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-MenuButton')
  const dir = [1,2].includes(mode) ? 'rtl' : 'ltr'
  const local = [1,3].includes(mode) ? 'rtl' : 'ltr'
  const open = dir==='rtl' ? 'ArrowLeft' : 'ArrowRight'
  const close = dir==='rtl' ? 'ArrowRight' : 'ArrowLeft'
  const setup = ['Tab', ...Array(mode).fill('Enter'), 'Tab']
  for (const k of setup) await page.keyboard.press(k)
  await page.waitForFunction(({dir,local})=>{
    const b=document.querySelector('.fui-MenuButton')
    return b===document.activeElement && b.closest('.fui-FluentProvider').dir===dir &&
      getComputedStyle(b).direction===local
  },{dir,local},{timeout:3000})
  return {dir,local,open,close,setup}
}

async function sample(page, root, key, mode, dark) {
  const {dir,local,open,close,setup}=await mount(page,mode,dark)
  const states=[]
  const keys=resize?['Enter',open,720,'ArrowDown',590,720,900,'ArrowUp',close]:
    childWrap?['Enter',open,'ArrowDown','ArrowUp',close]:['Enter',open,close]
  let selected=3
  for(const k of keys){
    if(typeof k==='number') await page.setViewportSize({...viewport,width:k})
    else await page.keyboard.press(k)
    if(k==='ArrowDown')selected=4
    if(k==='ArrowUp')selected=3
    await page.waitForTimeout(500)
    const state = await page.evaluate(()=>{
      function record(e) {
        const {x,y,width,height}=e.getBoundingClientRect()
        return {text:e.textContent,dir:getComputedStyle(e).direction,box:[x,y,width,height]}
      }
      const all=sel=>Array.from(document.querySelectorAll(sel),record)
      const extra={}
      if(window.triggerDetails) {
        const item=document.querySelector('[role=menuitem]')
        extra.expanded=item.getAttribute('aria-expanded')
        extra.popup=item.getAttribute('aria-haspopup')
        extra.glyphs=['.fui-MenuButton__icon','.fui-MenuButton__menuIcon','.fui-MenuItem__icon','.fui-MenuItem__submenuIndicator']
          .map(sel=>{
            const visible=Array.from(document.querySelectorAll(sel+' svg')).filter(e=>e.getClientRects().length)
            if(visible.length!==1)throw new Error('Expected one visible glyph for '+sel)
            return {...record(visible[0]),text:sel.slice(5)}
          })
        extra.mark=record(item.querySelector('.fui-MenuItem__checkmark'))
        extra.mark.visibility=getComputedStyle(item.querySelector('.fui-MenuItem__checkmark')).visibility
      }
      if(window.childGroup) extra.groups=all('.fui-MenuGroup[role=group]')
      if(window.childHeading) {
        extra.headers=Array.from(document.querySelectorAll('.fui-MenuGroupHeader'), header=>{
          const group=header.closest('[role=group]')
          if(!header.id || group.getAttribute('aria-labelledby')!==header.id) throw Error('Unlabelled group')
          const s=getComputedStyle(header)
          const range=document.createRange()
          range.selectNodeContents(header)
          const box=({x,y,width,height})=>({x,y,width,height})
          const fragments=Array.from(range.getClientRects(),box)
          const run={text:header.textContent,lines:fragments.length,fragments,box:box(range.getBoundingClientRect()),
            font:[s.fontSize,s.fontWeight,s.lineHeight].map(parseFloat)}
          return {...record(header),padding:[s.paddingLeft,s.paddingRight],align:s.textAlign,runs:[run]}
        })
      }
      if(window.childWrap){
        const active=document.activeElement
        const ring=getComputedStyle(active,'::after')
        extra.focusRing={box:record(active).box,visible:active.hasAttribute('data-fui-focus-visible'),
          width:ring.borderTopWidth,color:ring.borderTopColor,edge:[ring.left,ring.top,ring.right,ring.bottom]}
      }
      if(window.wrappedMenu || window.triggerDetails || window.childWrap) {
        extra.subtitle=all('.fui-MenuItem__subText')
        extra.runs=[]
        for(const item of document.querySelectorAll('[role=menuitem]')) {
          const walker=document.createTreeWalker(item,NodeFilter.SHOW_TEXT)
          for(let n=walker.nextNode();n;n=walker.nextNode()){
            const range=document.createRange()
            range.selectNodeContents(n)
            const box=({x,y,width,height})=>({x,y,width,height})
            const fragments=Array.from(range.getClientRects(),box)
            const run={text:n.data,lines:fragments.length,fragments,box:box(range.getBoundingClientRect())}
            if(window.childWrap){
              const s=getComputedStyle(n.parentElement)
              run.font=[s.fontSize,s.fontWeight,s.lineHeight].map(parseFloat)
            }
            extra.runs.push(run)
          }
        }
      }
      return {...extra,focus:document.activeElement.textContent,trigger:all('.fui-MenuButton'),
        panels:all('.fui-MenuPopover'), items:all('[role=menuitem]'),
        labels:all('.fui-MenuItem__content,.fui-MenuItem__secondaryContent,.fui-MenuItem__submenuIndicator')}
    })
    const nested=states.length>0 && states.length<keys.length-1
    const target=nested?selected:0
    if(resize) {
      state.width=await page.evaluate(()=>innerWidth)
      state.placements=await page.locator('.fui-MenuPopover').evaluateAll(nodes=>nodes.map(n=>n.dataset.popperPlacement))
    }
    assert.equal(state.panels.length,nested?2:1)
    assert.equal(state.items.length,nested?5:3)
    assert.equal(state.focus,state.items[target].text)
    if(childWrap)assert.deepEqual(state.focusRing.box,state.items[target].box)
    else assert.equal(state.focus,nested?'Mail':details?state.items[0].text:'Share')
    const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{caret:'initial'})
    states.push({key:k,...state,hashes})
  }
  return {dir,local,setup,states}
}

async function run() {
  const mode=resize?'child-resize':childHeading?'child-heading':childGroup?'child-group':childWrap?'child-wrap':details?'trigger-details':wrapped?'wrapped':'direction'
  assert.deepEqual(process.argv.slice(2),mode==='direction'?[]:['--'+mode])
  const root=fs.mkdtempSync('../../target/rust/menu-popup-'+mode+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]) for(let mode=0;mode<4;mode++){
      const key=[theme,scale,mode].join('-')
      for(let attempt=1;attempt<=6;attempt++){
        const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
        try{
          const data=await sample(page,root,key,mode,theme==='dark')
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),viewport,theme,scale,...data},null,2))
          console.log(key,data.states[1].panels.map(p=>[p.dir,...p.box]))
          break
        } catch(e){
          if(attempt===6 || !e.message.includes('Unstable Web capture:')) throw e
        } finally { await page.close() }
      }
    }
  } finally { await browser.close() }
}
module.exports={mount,viewport,version}
if(require.main===module) run().catch(e=>{console.error(e);process.exitCode=1})
