const fs=require('node:fs'), path=require('node:path'),assert=require('node:assert/strict')
const ref=__dirname, local=require('node:module').createRequire(path.join(ref,'package.json'))
const {chromium}=local('playwright-core'), {settle}=local('./stable.cjs')
const version=local('@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const root=path.resolve(ref,'../../target/rust')
fs.mkdirSync(root,{recursive:true})
const out=fs.mkdtempSync(path.join(root,'combo-revision-web-'))
console.log(out)
process.env.TMP=process.env.TEMP=process.env.TMPDIR=out
const jsx=fs.readFileSync(path.join(ref,'combobox_revision.jsx'),'utf8')
fs.writeFileSync(path.join(out,'revision.jsx'),jsx)
const code=local('esbuild').buildSync({stdin:{contents:jsx,resolveDir:ref,loader:'jsx'},bundle:true,write:false}).outputFiles[0].text
const keys=['1','ArrowDown','b','1','z','4','1','z','2','1','3','ArrowDown','1','Escape','1']
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
 assert.match(browser.version(),/^159\./)
 const data={version,browser:browser.version(),keys,states:{}}
 for(const theme of ['light','dark'])for(const scale of [1,2]){
 const page=await browser.newPage({offline:true,viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
 const errors=[]
 page.on("pageerror",error=>errors.push(error.message))
 await page.setContent('<body style="margin:0"><div id="app"></div></body>')
 await page.evaluate(dark=>window.dark=dark,theme==='dark')
 await page.addScriptTag({content:code})
 await page.locator('input').focus()
 await settle(page)
 const rows=data.states[theme+'-'+scale]=[]
 for(const key of keys){
  await page.keyboard.press(key);await settle(page)
  rows.push(await page.evaluate(()=>{
   const e=document.querySelector('input')
   const id=e.getAttribute('aria-activedescendant')
   const option=id?document.getElementById(id):null
   if(id && !option)throw Error('Unresolved active option')
   return [e===document.activeElement,e.value,e.getAttribute('aria-expanded')==='true',option?.textContent??null,document.getElementById('log').textContent,document.getElementById('status').textContent]
  }))
 }
 assert.deepEqual(errors,[])
 assert.deepEqual(rows,data.states['light-1'])
 await page.close()
 }
 fs.writeFileSync(path.join(out,'reference.json'),JSON.stringify(data,null,2))
 console.log(data.states['light-1'].map((r,i)=>[keys[i],r[1],r[3]]))
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
