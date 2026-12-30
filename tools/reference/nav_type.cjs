const fs = require('node:fs')
const { chromium } = require('playwright-core')
const { capture, settle } = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const script = require('esbuild').buildSync({
  stdin:{ loader:'jsx', resolveDir:__dirname, contents:`
    import React from 'react'
    import {createRoot} from 'react-dom/client'
    import {Nav,AppItem,AppItemStatic,NavItem,MenuList,MenuItem,Accordion,AccordionItem,AccordionHeader,
      FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
    const theme = window.dark ? webDarkTheme : webLightTheme
    const custom = {...theme,fontFamilyBase:'Arial',
      fontSizeBase100:'11px',lineHeightBase100:'16px',
      fontSizeBase200:'14px',lineHeightBase200:'18px',
      fontSizeBase300:'16px',lineHeightBase300:'24px',
      fontSizeBase400:'18px',lineHeightBase400:'26px',
      fontSizeBase500:'22px',lineHeightBase500:'30px'}
    createRoot(document.querySelector('#app')).render(
      <FluentProvider theme={theme} style={{display:'flex',gap:36,padding:16,height:508,boxSizing:'border-box'}}>
        {[theme,custom].map((t,i)=><FluentProvider key={i} theme={t}
          style={{display:'flex',flexDirection:'column',width:312,gap:24}}>
          <Nav defaultSelectedValue="home">
            <AppItemStatic>Workspace</AppItemStatic>
            <AppItem>Calendar</AppItem>
            <NavItem value="home">Home</NavItem>
            <NavItem value="files" href="#files">Files</NavItem>
          </Nav>
          <MenuList aria-label="Actions">
            <MenuItem subText="Send a copy" secondaryContent="Ctrl+S">Share</MenuItem>
            <MenuItem>Rename</MenuItem>
          </MenuList>
          <Accordion>
            {['Account','Notifications','News','Tasks'].map((name,i)=>
              <AccordionItem value={name} key={name}>
                <AccordionHeader size={['small','medium','large','extra-large'][i]}>{name}</AccordionHeader>
              </AccordionItem>)}
          </Accordion>
        </FluentProvider>)}
      </FluentProvider>)
  ` }, bundle:true,write:false
}).outputFiles[0].text
async function run() {
  const root = fs.mkdtempSync('../../target/rust/nav-type-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale
      const page = await browser.newPage({offline:true,viewport:{width:692,height:508},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(v=>window.dark=v,theme==='dark')
      await page.addScriptTag({content:script})
      await page.waitForSelector('.fui-AccordionHeader__button',{timeout:5000})
      await settle(page)
      const rows=await page.evaluate(()=>Array.from(document.querySelectorAll(
        '.fui-AppItem,.fui-AppItemStatic,.fui-NavItem,.fui-MenuItem,.fui-MenuItem__subText,'+
        '.fui-MenuItem__secondaryContent,.fui-AccordionHeader__button'),n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        const {fontWeight,fontFamily,fontSize,lineHeight}=getComputedStyle(n)
        const role = [...n.classList].find(c=>c.startsWith('fui-'))
        return {x,y,width,height,role,fontWeight,fontFamily,fontSize,lineHeight,label:n.getAttribute('aria-label')||n.textContent}
      }))
      const hashes=await capture(page,root+'/'+key+'.png',{store:root+'/frames'})
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),theme,scale,rows,hashes}))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
