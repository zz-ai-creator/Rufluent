const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['field-links.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../.local/m10/field-links'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:360,height:360}})
    await page.setContent('<body style="margin:0"><main></main></body>')
    await page.addScriptTag({content:code})
    await page.waitForSelector('input')
    const frames=await capture(page,root+'/rest.png')
    const rows=await page.locator('input').evaluateAll(inputs=>inputs.map(el=>{
      const ids=el.getAttribute('aria-describedby').split(/\s+/)
      return {id:el.id,required:el.required,invalid:el.getAttribute('aria-invalid')==='true',
        description:ids.map(id=>document.getElementById(id).innerText.trim()).join(' '),
        ids,associated:el.labels[0].htmlFor===el.id}
    }))
    assert.equal(new Set(rows.map(r=>r.id)).size,2)
    for(const [i,label] of ['Permissions','Options'].entries()){
      await page.locator('.fui-Field > label').filter({hasText:label}).click({timeout:3000})
      const input=page.locator('input').nth(i)
      rows[i].focused=await input.evaluate(el=>el===document.activeElement)
      rows[i].checked=await input.isChecked()
    }
    console.log(rows)
    fs.writeFileSync('../../catalog/field-links-react.json',JSON.stringify({version,browser:browser.version(),frames,rows},null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
