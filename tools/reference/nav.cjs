const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['nav.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const mode=process.argv[2]||'--medium'
  const split=mode==='--split'
  const apps=mode==='--apps'
  const drawer=['--drawer','--tabbable'].includes(mode)
  const categories=['--categories','--exclusive','--locked'].includes(mode)
  assert((split||apps||drawer||categories||['--medium','--small','--controlled'].includes(mode))&&process.argv.length<=3)
  const root=fs.mkdtempSync('../../target/rust/nav-'+mode.slice(2)+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:640,height:420},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.evaluate(settings=>Object.assign(window,settings),{density:mode==='--small'?'small':'medium',controlled:mode==='--controlled',categories,drawer,apps,split,tabbable:mode==='--tabbable',locked:mode==='--locked',multiple:mode!=='--exclusive'})
      await page.addScriptTag({content:code})
      await page.waitForSelector(drawer?'.fui-NavDrawer':'.fui-Nav')
      const cdp=await page.context().newCDPSession(page)
      const actions=split?
        ['start','Tab','Tab','Tab','Enter','Tab','Space','Tab','Shift+Tab','Shift+Tab']:
        apps?
        ['start','Tab','Tab','Enter','Tab','Space','Tab','Enter','Space','Tab','Shift+Tab']:
        drawer?
        ['start','Tab','Tab','ArrowUp','ArrowDown','ArrowDown','Enter','End','Space','Home','Tab','Tab','Shift+Tab','Shift+Tab','ArrowUp','Tab']:
        categories?
        ['start','Tab','Tab','Tab','Enter','Tab','Space','Shift+Tab','Space','Enter','Tab','Tab','Enter','Tab','Space','Tab','Enter','Shift+Tab','Enter','Tab','Tab','Shift+Tab']:
        ['start','Tab','Tab','ArrowDown','Tab','Enter','Space','Tab','Enter','Tab','Shift+Tab','Shift+Tab']
      if(!categories&&!drawer&&!apps&&!split)for(const label of ['Home','Disabled','Reports','Settings']){
        const b=await page.getByText(label,{exact:true}).boundingBox()
        actions.push([Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)],'down','up')
      }
      if(!categories&&!drawer&&!apps&&!split)actions.push([620,390],'Shift+Tab')
      if(split)for(const cls of ['.fui-SplitNavItem__navItem','.fui-SplitNavItem__actionButton','nav button:last-of-type.fui-NavItem']){
        const b=await page.locator(cls).last().boundingBox()
        actions.push([Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)],'down','up')
      }
      if(apps)for(const cls of ['.fui-Hamburger','.fui-AppItemStatic','button.fui-AppItem','a.fui-AppItem']){
        const b=await page.locator(cls).boundingBox()
        actions.push([Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)],'down','up')
      }
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll(drawer?'[role=navigation],[role=navigation] button':'nav,h3,nav button,nav a,[role=separator],.fui-AppItemStatic')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            const line=getComputedStyle(el,'::after')
            return {x,y,width,height,tag:el.matches('[role=navigation]')?'nav':el.localName,cls:el.classList[0],text:el.getAttribute('aria-label')||el.textContent,
              expanded:el.getAttribute('aria-expanded'),path:el.querySelector('svg path')?.getAttribute('d'),
              current:el.getAttribute('aria-current'),href:el.getAttribute('href'),disabled:el.matches(':disabled'),
              ariaDisabled:el.getAttribute('aria-disabled'),tab:el.tabIndex,focus:document.activeElement===el,
              color:css.color,opacity:css.opacity,pointerEvents:css.pointerEvents,background:css.backgroundColor,padding:css.padding,margin:css.margin,
              border:css.border,borderRight:css.borderRight,font:css.font,outline:css.outline,shadow:css.boxShadow,
              after:[line.content,line.width,line.height,line.left,line.top,line.backgroundColor,line.borderRadius]}
          })
          const parts=[...document.querySelectorAll('.fui-NavDrawerHeader,.fui-NavDrawerBody,.fui-NavDrawerFooter')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,padding:css.padding,font:css.font,margin:css.margin,gap:css.gap}
          })
          return {parts,boxes,action:index,history:document.querySelector('#history')?.textContent,activeLabel:document.activeElement.getAttribute('aria-label')||undefined,focus:document.activeElement===document.body?null:document.activeElement.textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['button','link','navigation','heading','separator'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,mode,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
