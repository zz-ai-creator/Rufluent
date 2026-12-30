const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tabs.jsx'],bundle:true,write:false}).outputFiles[0].text
const reentry=process.argv.includes('--reentry')
const skins=process.argv.includes('--appearances')?['subtle-circular','filled-circular','subtle']:null
const icons=!!skins||process.argv.includes('--icons')
const pointer=process.argv.includes('--pointer')
assert(!(reentry&&pointer))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/'+(skins?'appearances-':icons?'icons-':'')+(reentry?'tabs-reentry-web-':pointer?'tabs-pointer-web-':'tabs-web-'))
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:400,height:320},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(config=>Object.assign(window,config),{dark:theme==='dark',icons,skins})
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=tab]')
      const cdp=await page.context().newCDPSession(page)
      const tabs=page.getByRole('tab')
      const sequence=pointer?
        ['rest',...[1,2,4,7,6].flatMap(i=>['hover'+i,'down'+i,'up'+i])]:reentry?
        ['rest','Tab','ArrowRight','Tab','Shift+Tab','ArrowLeft','End','Enter','Home','Tab','Shift+Tab','Tab','Tab','ArrowDown','Shift+Tab','Tab']:
        ['rest','Tab','ArrowRight','Space','Home','Enter','Tab','ArrowRight','End','Tab','ArrowDown','Enter','ArrowUp','click4','click4','click3']
      for(const action of sequence){
        if(action.startsWith('hover')){
          const b=await tabs.nth(Number(action.slice(5))).boundingBox()
          await page.mouse.move(Math.floor(b.x+b.width/2),Math.floor(b.y+b.height/2))
        }else if(action.startsWith('down'))await page.mouse.down()
        else if(action.startsWith('up'))await page.mouse.up()
        else if(action.startsWith('click'))await tabs.nth(Number(action.slice(5))).click()
        else if(action!=='rest')await page.keyboard.press(action)
        await settle(page)
        const boxes=await tabs.evaluateAll(items=>items.map(b=>{
          const {x,y,width,height}=b.getBoundingClientRect()
          const style=getComputedStyle(b),content=getComputedStyle(b.querySelector('.fui-Tab__content')||b)
          const indicator=getComputedStyle(b,'::after')
          const icon=b.querySelector('svg')
          const rect=icon?.getBoundingClientRect()
          const glyph=icon?{bounds:[rect.x,rect.y,rect.width,rect.height],color:getComputedStyle(icon).color}:null
          return {glyph,paint:[style.backgroundColor,style.borderColor,style.color,style.boxShadow],bounds:[x,y,width,height],name:b.value,selected:b.getAttribute('aria-selected'),disabled:b.disabled,focused:document.activeElement===b,
            style:[style.padding,content.font,content.color,indicator.inset,indicator.backgroundColor,indicator.borderRadius,getComputedStyle(b,'::before').backgroundColor]}
        }))
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>['tab','tablist'].includes(n.role.value)).map(n=>[n.role.value,n.name.value])
        assert.equal(ax.length,12)
        const history=await page.locator('.fui-FluentProvider > span').innerText()
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
        states.push({action,boxes,ax,history,hashes})
        if(key==='light-1')console.log(action,boxes.find(b=>b.focused)?.name,history)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,reentry,pointer,icons,skins,chrome:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
