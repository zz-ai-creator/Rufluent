const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({stdin:{loader:'jsx',resolveDir:process.cwd(),contents:`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webDarkTheme,webLightTheme,Title2,Caption1,Button,Dialog,DialogSurface,DialogTitle,DialogBody,DialogContent,DialogActions,Popover,PopoverTrigger,PopoverSurface,OverlayDrawer,DrawerBody} from '@fluentui/react-components'
const labels=['Input events','Typography','Textarea','Radio groups','Fields','Numbers','Cards','Accordion','Tabs','Breadcrumbs','Buttons']
function Rail(){
  const [layer,setLayer]=React.useState('')
  window.openLayer=setLayer
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div id="rail" style={{display:'flex',flexDirection:'column',width:220,height:640,padding:24,
        boxSizing:'border-box',gap:16,background:window.dark?'#292929':'white'}}>
      <Title2>Rufluent</Title2><Caption1>COMPONENTS</Caption1>
      {labels.map(label=><Button key={label} style={{flexShrink:0}}>{label}</Button>)}
    </div>
    {layer==='dialog'&&<Dialog open><DialogSurface><DialogBody>
      <DialogTitle>Save changes?</DialogTitle><DialogContent>The report has unsaved changes.</DialogContent>
      <DialogActions><Button>Cancel</Button><Button appearance="primary">Confirm save</Button></DialogActions>
    </DialogBody></DialogSurface></Dialog>}
    {layer==='popover'&&<div style={{position:'absolute',left:252,top:444}}>
      <Popover open><PopoverTrigger disableButtonEnhancement><Button>Report tools</Button></PopoverTrigger>
        <PopoverSurface aria-label="Report actions"><div style={{display:'flex',flexDirection:'column',gap:8}}>
          <Button>Archive report</Button><Button>Export report</Button>
        </div></PopoverSurface>
      </Popover>
    </div>}
    {layer==='overlay'&&<OverlayDrawer open position="end"><DrawerBody><Button>Close</Button></DrawerBody></OverlayDrawer>}
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Rail/>)
`},bundle:true,write:false}).outputFiles[0].text
async function run(){
  const out=fs.mkdtempSync('../../target/rust/gallery-rail-web-')
  console.log(out)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({locale:'en-US',viewport:{width:880,height:640},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('#rail button')
      const cdp=await page.context().newCDPSession(page)
      for(const state of ['rest',0,1,2,3,4,5,6,7,8,'popover','dialog','overlay']){
        if(typeof state==='number')await page.keyboard.press('Tab')
        else if(state!=='rest'){
          await page.evaluate(name=>window.openLayer(name),state)
          await page.waitForFunction(label=>document.activeElement.textContent===label,({dialog:'Cancel',overlay:'Close',popover:'Archive report'})[state])
        }
        const file=out+'/'+theme+'-'+scale+'-'+state
        const hashes=await capture(page,file+'.png',{store:out+'/frames'})
        const cells=await page.locator('#rail > *').evaluateAll(nodes=>nodes.map(n=>{
          const {x,y,width,height}=n.getBoundingClientRect(),s=getComputedStyle(n)
          return {box:[x,y,width,height],label:n.textContent,font:[s.fontSize,s.fontWeight,s.lineHeight],
            disabled:!!n.disabled,focused:n===document.activeElement}
        }))
        assert.equal(cells.length,13)
        assert.deepEqual(cells.filter(c=>c.focused),typeof state==='number'?[cells[2+state]]:[])
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>!n.ignored&&n.role.value==='button').map(n=>n.name.value)
        if(!['dialog','overlay','popover'].includes(state))assert.deepEqual(ax,cells.slice(2).map(c=>c.label))
        fs.writeFileSync(file+'.json',JSON.stringify({version,state,theme,scale,cells,ax,hashes}))
      }
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
