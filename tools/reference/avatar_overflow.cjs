const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['avatar_overflow.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const reverse=process.argv.includes('--reverse')
  const initial=reverse||process.argv.includes('--initial')
  const controlled=process.argv.includes('--controlled')
  assert(!(initial&&controlled))
  const behavior=process.argv.includes('--behavior')
  assert(!behavior || initial || controlled)
  const mode=reverse?'reverse':initial?'initial':controlled?'controlled':'overflow'
  const root=fs.mkdtempSync('../../target/rust/avatar-'+mode+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(flags=>Object.assign(window,flags),{dark:theme==="dark",initial,controlled})
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-AvatarGroup')
      const cdp=await page.context().newCDPSession(page)
      const actions=initial?['start','Tab','Shift+Tab','Escape',reverse?'Shift+Tab':'Tab']:
        controlled?['start','Tab','Tab','Enter','Enter','Tab','Escape','Escape','Tab']:
        ['start','Tab','Tab','Enter','Tab','Shift+Tab','Escape','Space','outside','trigger','inside','before','after']
      for(const action of actions){
        if(action==='outside') await page.mouse.click(440,420)
        else if(action==='trigger') await page.locator('.fui-AvatarGroup button').click()
        else if(action==='inside') await page.mouse.click(55,135)
        else if(action==='before') await page.mouse.click(55,40)
        else if(action==='after') await page.mouse.click(55,135)
        else if(action!=='start') await page.keyboard.press(action)
        await settle(page)
        // Let delayed avatar paint and tooltip work complete before stability sampling.
        await page.waitForTimeout(500)
        const hashes=behavior?null:await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const measure=async()=>{
          const dom=await page.evaluate(()=>{
            const selector='.fui-AvatarGroup,.fui-AvatarGroup button,[role=dialog],ul[role=list],.fui-AvatarGroupItem,.fui-Avatar, .fui-Button'
            const boxes=[...document.querySelectorAll(selector)].map(el=>{
              const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
              return {x,y,width,height,tag:el.localName,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
                margin:css.margin,padding:css.padding,color:css.color,background:css.backgroundColor,border:css.border,
                radius:css.borderRadius,shadow:css.boxShadow,font:css.font,outline:css.outline,overflow:css.overflow}
            })
            return {boxes,focus:document.activeElement.localName,hits:document.querySelector('.fui-FluentProvider > div > span:last-child')?.textContent,
              expanded:document.querySelector('.fui-AvatarGroup button').getAttribute('aria-expanded')}
          })
          const {nodes}=await cdp.send('Accessibility.getFullAXTree')
          const ax=nodes.filter(n=>!n.ignored).map(n=>({role:n.role.value,name:n.name?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
          return {...dom,ax}
        }
        const reading=await measure()
        if(behavior) for(let i=1;i<5;i++){
          await settle(page)
          assert.deepEqual(await measure(),reading)
        }
        states.push({action,hashes,...reading})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,mode,behavior,states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
