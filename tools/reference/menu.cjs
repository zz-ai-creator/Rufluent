const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['menu.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/menu'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:360,height:360},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Button')
      const key=scheme+'-'+scale
      const states={}
      for(const action of ['rest','Actions','ArrowDown','ArrowUp','Escape','reopen','Copy','outsideOpen','After']){
        if(action.startsWith('Arrow')||action==='Escape') await page.keyboard.press(action)
        else if(action!=='rest'){
          const text=['reopen','outsideOpen'].includes(action)?'Actions':action
          await page.getByText(text,{exact:true}).click({timeout:3000})
          await page.mouse.move(350,350)
        }
        await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await require('./stable.cjs').settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+action+'.png')
        const rows=await page.locator('.fui-Button,.fui-MenuPopover,.fui-MenuItem').evaluateAll(nodes=>nodes.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const css=getComputedStyle(el)
          return {name:el.matches('.fui-MenuPopover')?'popup':el.textContent,x,y,width,height,
            role:el.role||el.localName,focused:el===document.activeElement,disabled:el.ariaDisabled==='true',
            color:css.color,background:css.backgroundColor,shadow:css.boxShadow,
            font:css.fontFamily,size:css.fontSize,weight:css.fontWeight,lineHeight:css.lineHeight,
            whiteSpace:css.whiteSpace,letterSpacing:css.letterSpacing,padding:css.padding,radius:css.borderRadius}
        }))
        assert.equal(rows.length,['Actions','ArrowDown','ArrowUp','reopen','outsideOpen'].includes(action)?6:2)
        const tree=await page.evaluate(()=>Array.from(document.querySelectorAll('button,.fui-MenuPopover,[role=menu],[role=menuitem]'),el=>({
          tag:el.localName,role:el.role||el.localName,id:el.id,controls:el.getAttribute('aria-controls'),owns:el.getAttribute('aria-owns'),
          expanded:el.ariaExpanded,popup:el.getAttribute('aria-haspopup'),labelledBy:el.getAttribute('aria-labelledby'),
          tabIndex:el.tabIndex,disabled:el.ariaDisabled
        })))
        states[action]={hashes,rows,tree,events:await page.evaluate(()=>window.events)}
      }
      report.cases[key]=states
      await page.close()
    }
    fs.writeFileSync(root+'/reference.json',JSON.stringify(report))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
