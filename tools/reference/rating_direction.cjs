const assert=require('node:assert/strict')
const fs=require('node:fs')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({
  entryPoints:['rating_direction.jsx'],bundle:true,write:false,
}).outputFiles[0].text
const viewport={width:320,height:260}

async function measure(page,root,key){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-RatingItem')
  const states=[]
  async function sample(action){
    if(Array.isArray(action))await page.mouse.move(...action)
    else await page.keyboard.press(action)
    const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
    const frame=await page.evaluate(()=>{
      const box=n=>{
        const {x,y,width,height}=n.getBoundingClientRect()
        return [x,y,width,height]
      }
      const groups=Array.from(document.querySelectorAll('.fui-Rating'),group=>({
        label:group.getAttribute('aria-label'),box:box(group),dir:getComputedStyle(group).direction,
        items:Array.from(group.querySelectorAll('.fui-RatingItem'),item=>({
          box:box(item),inputs:Array.from(item.querySelectorAll('input'),input=>{
            const [x,y,w,h]=box(input)
            return {box:[x,y,w,h],label:input.getAttribute('aria-label'),checked:input.checked,
              hit:document.elementFromPoint(x+w/2,y+h/2)===input}
          }),
        })),
      }))
      return {groups,focus:document.activeElement.textContent,
        dir:document.querySelector('.fui-FluentProvider .fui-FluentProvider').dir}
    })
    states.push({...frame,action,hashes})
  }
  for(const key of ['Tab','Enter']){
    await sample(key)
    const star=states.at(-1).groups[0].items[3]
    for(const {box:[x,y,w,h]} of star.inputs)await sample([x+w/2,y+h/2])
    await sample([310,250])
  }
  await sample('Enter')
  assert.deepEqual(states[0].groups,states.at(-1).groups)
  assert.deepEqual(states[0].hashes,states.at(-1).hashes)
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/rating-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
      try{
        const states=await measure(page,root,key)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),
          viewport,theme,scale,states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
