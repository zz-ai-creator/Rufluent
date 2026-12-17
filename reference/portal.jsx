import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Portal,PortalMountNodeProvider,tokens,Link,Button,SplitButton,ToggleButton,CompoundButton,MenuButton} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Example({scheme,reverse}){
 const [expanded,set]=React.useState(true),[host,setHost]=React.useState(null),[other,setOther]=React.useState(null);
 const trigger=React.useRef(null);
 const panel=(label,left,top)=><div data-panel={label} style={{position:'absolute',left,top,width:160,height:88,borderRadius:8,background:tokens.colorNeutralBackground1}}>
 <Button appearance="primary" style={{position:'absolute',insetInlineStart:12,top:28,width:112,height:32}} onClick={()=>{
 if(label==='Close'){set(false);trigger.current.focus()}else window.clicks++;
 }}>{label}</Button></div>;
 return <FluentProvider theme={themes[scheme]} dir={reverse?'rtl':'ltr'} style={{background:'transparent'}}>
 <div style={{position:'absolute',left:24,top:24,width:168,height:56,overflow:'hidden',background:tokens.colorNeutralBackground1}}>
 <Button ref={trigger} style={{position:'absolute',top:12,left:12,width:144,height:32}} onClick={()=>set(!expanded)}>Toggle panels</Button>
 {expanded&&host&&other&&<>
 <Portal>{panel('Window',24,116)}</Portal>
 <PortalMountNodeProvider value={host}>
 <Portal>{panel('Provider',8,16)}
 <Portal mountNode={other}>{panel('Close',8,16)}</Portal></Portal>
 </PortalMountNodeProvider></>}
 </div>
 <div ref={setHost} id="host" style={{position:'absolute',left:192,top:100,width:176,height:120}}/>
 <div ref={setOther} id="other" style={{position:'absolute',left:368,top:100,width:176,height:120}}/>
 </FluentProvider>
}
window.show=o=>{window.clicks=0;root.render(<Example key={o.id} {...o}/>)};

function Rows({open,rows,hidden,columns}){
 const [target,setTarget]=React.useState(null);
 return <FluentProvider theme={webLightTheme}>
  <div ref={setTarget} style={{position:'absolute',left:20,top:12,width:240,height:128}}/>
  {target&&open&&<Portal>
   {rows.map((id,index)=><Portal key={index}>
    {id!==hidden&&<Portal>
     {Array.from({length:columns},(_,column)=><Portal key={column} mountNode={target}>
      <button style={{position:'absolute',left:column*40,top:index*32,width:32,height:24}}
       onClick={()=>window.hits.push([index,id,column])}>{id}</button>
     </Portal>)}
    </Portal>}
   </Portal>)}
  </Portal>}
 </FluentProvider>;
}
window.showRows=props=>{window.hits=[];root.render(<Rows {...props}/>)};

function HitCounter(){
 const [count,setCount]=React.useState(0);
 return <button data-counter style={{position:'absolute',left:4,top:4,width:32,height:24}}
  onClick={()=>{window.hits.push(count+1);setCount(count+1)}}>{count}</button>;
}
function Moving({mode,provided,open,keyed=true}){
 const [left,setLeft]=React.useState(null),[right,setRight]=React.useState(null);
 const target=mode===0?left:mode===1?right:mode===2?left:undefined;
 return <FluentProvider theme={webLightTheme}>
  <div ref={setLeft} style={{position:'absolute',left:80,top:0,width:60,height:40}}/>
  <div ref={setRight} style={{position:'absolute',left:160,top:0,width:60,height:40}}/>
  {left&&right&&open&&(provided?
   <PortalMountNodeProvider key={keyed?(mode===2?0:mode):'stable'} value={target}><Portal><HitCounter/></Portal></PortalMountNodeProvider>:
   <Portal mountNode={target}><HitCounter/></Portal>)}
 </FluentProvider>;
}
window.moveLayer=props=>{window.hits=[];root.render(<Moving {...props}/>)};

function ClickPath({kind,stop,disabled,id}){
 const [host,setHost]=React.useState(null);
 const focusable=stop==='focusable'||stop==='both';
 const Target={Button,ToggleButton,CompoundButton,MenuButton}[kind];
 const log=step=>event=>{
  window.pathEvents.push(step+':'+event.target.closest('[data-case]').id);
  if(stop===step)event.stopPropagation();
 };
 return <FluentProvider theme={webLightTheme}>
  <div ref={setHost} onClick={log('physical')} style={{position:'absolute',left:120,top:0}}/>
  <div onClickCapture={log('outer-capture')} onClick={log('outer-bubble')}>
   <div onClickCapture={log('inner-capture')} onClick={log('inner-bubble')}>
    {host&&<Portal mountNode={host}>
     {kind.startsWith('Touch')?<div id="action" data-case={id}
      onClick={kind==='TouchArea'?log('target'):undefined}
      style={{width:112,height:64,pointerEvents:disabled?'none':'auto'}}>Run</div>:
     kind.startsWith('Link')?<Link id="action" data-case={id} disabled={disabled} disabledFocusable={focusable}
      href={kind==='LinkAnchor'?'#run':undefined} as={kind==='LinkSpan'?'span':undefined}
      style={{display:"block",width:112,height:64}} onClick={e=>{e.preventDefault();log('target')(e)}}>Run</Link>:
     kind.startsWith('Split')?<SplitButton disabled={disabled} disabledFocusable={focusable}
      primaryActionButton={{id:"action","data-case":id,onClick:log("target")}}
      menuButton={{id:"menu","data-case":id,onClick:log("target")}}>Run</SplitButton>:
     <Target data-case={id} id="action" disabled={disabled} disabledFocusable={focusable} onClick={log('target')}
      style={{width:112,height:64}}>Run</Target>}
    </Portal>}
   </div>
  </div>
 </FluentProvider>;
}
window.clickPath=props=>{window.pathEvents=[];root.render(<ClickPath key={props.id} {...props}/>)};
