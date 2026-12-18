const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const catalog=require('../../catalog/themes.json')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['preset-alignment.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function main(){
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-crash-reporter','--disable-breakpad']})
  try {
    for(const [token,style] of Object.entries({...catalog.typography,text:catalog.typography.body1})){
      const name=token[0].toUpperCase()+token.slice(1)
      if(process.argv.length>2 && !process.argv.slice(2).includes('R'+name))continue
      const dir='../../target/presets/R'+name+'/web'
      fs.mkdirSync(dir,{recursive:true})
      const metric=prop=>parseInt(catalog.themes.webLightTheme[style[prop].slice(6,-1)],10)
      const font=metric('fontSize'),line=metric('lineHeight')
      const width=Math.max(240,10*font),narrow=['Body1','Text'].includes(name)?62:4*font
      const report={version,browser:browser.version(),cases:{}}
      for(const scheme of ['light','dark'])for(const scale of [1,2]){
        const page=await browser.newPage({viewport:{width,height:9*line},deviceScaleFactor:scale})
        await page.setContent('<body style="margin:0"><main></main></body>')
        await page.evaluate(v=>window.fixture=v,{name,scheme,narrow})
        await page.addScriptTag({content:code})
        await page.waitForSelector('.fui-'+name)
        const key=scheme+'-'+scale
        const hashes=await capture(page,dir+'/'+key+'.png')
        const rows=await page.locator('.fui-'+name).evaluateAll(items=>items.map(el=>{
          const {x,y,width,height}=el.getBoundingClientRect()
          const {textAlign,direction,whiteSpace,overflow}=getComputedStyle(el)
          return {x,y,width,height,textAlign,direction,whiteSpace,overflow}
        }))
        assert.deepEqual(rows.map(r=>r.height),[2*line,line,line,line,line,line,line])
        report.cases[key]={hashes,rows}
        await page.close()
      }
      fs.writeFileSync(dir+'/reference.json',JSON.stringify(report,null,2))
      console.log(name,'stable')
    }
  } finally {await browser.close()}
}
main().catch(err=>{console.error(err);process.exitCode=1})
