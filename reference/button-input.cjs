const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path');
if(process.argv.length>4||(process.argv[3]!==undefined&&process.argv[3]!=='--cycle'))throw new Error('Invalid options');
const cycle=process.argv.includes('--cycle');
const dpi=Number(process.argv[2]??100);
if(![100,125,150].includes(dpi))throw new Error('Unsupported DPI');
const dir=path.resolve(__dirname,'../.local/button-input'+(cycle?'-cycle':dpi===100?'':'-'+dpi));
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'button-input.jsx')],
  write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const actions=['Tab','press-Enter','repeat-Enter','release-Enter','press-Space','repeat-Space','release-Space',
  'press-Space','Escape','release-Space','press-Space','Tab','release-Space','Enter','Space','Tab','Enter',
  'down 50 40','move 50 70','up 50 70','down 50 40','move 50 70','move 50 40','up 50 40','click 165 40','click 280 40'];
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try{
    const cases=[];
    const configs=cycle?[]:Array.from({length:6},(_,mode)=>({mode,scheme:0,size:1}));
    for(const scheme of [0,1,2])for(const size of [1,0,2])for(const mode of [6,7])configs.push({mode,scheme,size});
    for(const [id,config] of configs.entries()){
      const page=await browser.newPage({deviceScaleFactor:dpi/100,viewport:{width:360,height:80}});
      await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
      await page.addScriptTag({content:code});
      await page.evaluate(o=>show(o),config);
      await page.addStyleTag({content:'button{transition:none!important}'});
      const steps=[];
      const session=cycle?await page.context().newCDPSession(page):null;
      const scaling=['Tab','dpi125','press-Space','dpi150','release-Space','dpi100','Enter','dpi150',
        'click 50 40','move 2 2','dpi125','Tab','dpi100','Shift+Tab','Space','dpi125','dpi100'];
      const update='click 50 10';
      const dynamic=['Tab','Space',update,'Enter','Space','click 50 40',update,'Enter','Space',
        'click 50 40',update,'click 50 40','Space',update,update,update,'click 50 40','Enter'];
      for(const action of cycle?scaling:id>=6?dynamic:actions){
        const [key,...coords]=action.split(' '),target=coords.map(Number);
        if(key.startsWith('dpi')){
          await session.send('Emulation.setDeviceMetricsOverride',{
            width:360,height:80,deviceScaleFactor:Number(key.slice(3))/100,mobile:false});
        }else if(key==='Shift+Tab')await page.keyboard.press(key);
        else if(coords.length){
          await page.mouse.move(...target);
          if(key==='click')await page.mouse.click(...target);
          if(key==='down')await page.mouse.down();
          if(key==='up')await page.mouse.up();
        }else{
          const [type,k]=key.split('-');
          if(!k)await page.keyboard.press(key);
          else if(type==='release')await page.keyboard.up(k);
          else await page.keyboard.down(k);
        }
        if(cycle||id>=6)await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
        const state=await page.evaluate(()=>{
          const buttons=[...document.querySelectorAll('button')];
          return [buttons.indexOf(document.activeElement),Number(buttons[0].matches(':active:hover, :active:focus-visible')),
            Number(buttons[0].getAttribute('aria-pressed')==='true'),window.trace].join('/');
        });
        const file=path.join(dir,'react-'+id+'-'+steps.length+'.png');
        if(cycle){
          const {data}=await session.send('Page.captureScreenshot',{format:'png',fromSurface:true});
          fs.writeFileSync(file,Buffer.from(data,'base64'));
        }else await page.screenshot({path:file});
        const percent=cycle?await page.evaluate(()=>devicePixelRatio*100):dpi;
        steps.push({key,target,state,percent});
      }
      const boxes=await page.evaluate(()=>Array.from(document.querySelectorAll('button'),el=>{
        const {x,y,width,height}=el.getBoundingClientRect();
        return [x,y,width,height];
      }));
      cases.push({id,...config,boxes,steps});
      await page.close();
    }
    fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(cases));
  }finally{await browser.close()}
})();
