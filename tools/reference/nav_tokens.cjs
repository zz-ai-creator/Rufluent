const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle,capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const code=require('esbuild').buildSync({entryPoints:['nav_tokens.jsx'],bundle:true,write:false}).outputFiles[0].text
const points={rest:[1,1],app:[100,98],static:[100,136],selected:[100,176],
  primary:[100,216],press:[100,216],secondary:[258,216],pin:[258,216],drawer:[448,140]}

function inspect(){
  function read(selector){
    const el=document.querySelector(selector)
    const {x,y,width,height}=el.getBoundingClientRect()
    const style=getComputedStyle(el)
    return {box:[x,y,width,height],bg:style.backgroundColor,marker:getComputedStyle(el,'::after').backgroundColor,
      opacity:style.opacity,hover:el.matches(':hover'),active:el.matches(':active')}
  }
  return {Calendar:read('.fui-AppItem'),Workspace:read('.fui-AppItemStatic'),Home:read('.fui-NavItem'),
    Split:read('.fui-SplitNavItem'),Budget:read('.fui-SplitNavItem__navItem'),
    Pin:read('.fui-SplitNavItem__actionButton'),More:read('.fui-NavDrawer'),
    Profile:read('.fui-NavDrawer .fui-NavItem:first-child'),Settings:read('.fui-NavDrawer .fui-NavItem:last-child')}
}

async function run(){
  assert.equal(version,'9.75.0')
  const root=fs.mkdtempSync('../../target/rust/nav-tokens-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states={}
      const page=await browser.newPage({viewport:{width:640,height:320},colorScheme:theme,
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(value=>window.dark=value,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-SplitNavItem')
      for(const mode of ['custom','standard','restore']){
        if(mode!=='custom') await page.mouse.click(64,32)
        for(const [state,[x,y]] of Object.entries(points)){
          const press=state==='press'||state==='pin'
          if(press) await page.mouse.down()
          else await page.mouse.move(x,y)
          await settle(page)
          const row=await page.evaluate(inspect)
          if(press) assert(row[state==='pin'?'Pin':'Budget'].active)
          const name=mode+'-'+state
          const hashes=await capture(page,root+'/'+key+'-'+name+'.png',{frozen:true})
          assert.deepEqual(row,await page.evaluate(inspect))
          states[name]={row,hashes}
          if(press) await page.mouse.up()
        }
      }
      for(const state of Object.keys(points))
        assert.deepEqual(states['custom-'+state].row,states['restore-'+state].row)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
