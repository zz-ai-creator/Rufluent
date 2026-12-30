const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['color-sliders.jsx'],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const mode=process.argv[2]||'--accepted'
  assert(['--accepted','--locked','--vertical','--standalone','--alpha','--area','--area-locked','--area-keys'].includes(mode))
  const area=mode.startsWith('--area')
  const vertical=mode==='--vertical'
  const root=fs.mkdtempSync('../../target/rust/color-sliders-'+mode.slice(2)+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-partial-raster','--num-raster-threads=1','--run-all-compositor-stages-before-draw']})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:380,height:vertical||area?500:320},deviceScaleFactor:scale,reducedMotion:'reduce'})
      const blocked=[]
      if(mode==='--alpha')await page.route('**/*',route=>{
        blocked.push(route.request().url())
        return route.abort('internetdisconnected')
      })
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(settings=>Object.assign(window,settings),{area,alpha:mode==='--alpha',standalone:mode==='--standalone',vertical,dark:theme==='dark',locked:mode.endsWith('locked')})
      await page.addScriptTag({content:code})
      await page.waitForSelector('input[type=range]')
      await settle(page)
      const cdp=await page.context().newCDPSession(page)
      const actions=mode==='--area-keys'?[
        'start','Tab','Tab','Home','ArrowLeft','End','ArrowRight','ArrowUp','Tab',
        'Home','ArrowDown','End','ArrowUp','ArrowLeft','Shift+Tab','ArrowDown','Tab','Tab',
        'Shift+Tab','ArrowRight','Shift+Tab','Shift+Tab','Tab'
      ]:area?['start','Tab','Tab','ArrowRight','ArrowDown','Tab','Shift+Tab','ArrowUp','ArrowLeft',
        'Shift+Tab','Tab','Home','End','Tab',[174,222],'down',[99,147],[345,55],[12,386],[249,297],'up',
        [174,222],'down','up','Shift+Tab','ArrowDown','Tab']:['start','Tab','Tab','ArrowRight','Home','End','ArrowLeft','Tab','ArrowDown','End','Home',
        'Tab','ArrowRight','Home','End','Tab','Shift+Tab',[174,88],'down','up',[103,124],'down','up',[245,160],'down','up',[355,297]]
      if(vertical) {
        actions[17]=[34,222]
        actions[20]=[70,293]
        actions[23]=[106,151]
      }
      for(const action of actions){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(action!=='start')await page.keyboard.press(action)
        if(area||mode==='--alpha')await page.waitForTimeout(600)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        const dom=await page.evaluate(()=>{
          const boxes=[...document.querySelectorAll('.standalone,.fui-ColorPicker,.fui-ColorSlider,.fui-ColorSlider__rail,.fui-ColorSlider__thumb,.fui-AlphaSlider,.fui-AlphaSlider__rail,.fui-AlphaSlider__thumb,.fui-ColorArea,.fui-ColorArea__thumb,input')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],tabIndex:el.tabIndex,value:el.value,focus:el===document.activeElement,
              style:Object.fromEntries(['backgroundColor','backgroundImage','border','borderRadius','boxShadow','boxSizing','outline','transform','left'].map(k=>[k,css[k]]))}
          })
          return {boxes,history:document.querySelector('#status').textContent,html:document.querySelector('.standalone,.fui-ColorPicker').outerHTML}
        })
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&['slider','group','button'].includes(n.role.value)).map(n=>({
          role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        assert.equal(ax.filter(n=>n.role==='slider').length,area?2:3)
        states.push({action,hashes,...dom,ax})
      }
      if(mode==='--alpha')assert(blocked.length&&blocked.every(url=>url.endsWith('/transparent-pattern.png')))
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,mode,raster:'serial',blocked,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
