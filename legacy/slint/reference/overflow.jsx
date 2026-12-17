import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Overflow,OverflowItem,OverflowDivider,OverflowReorderObserver,useOverflowMenu,ToolbarButton} from '@fluentui/react-components';
import {Save20Regular,Delete20Regular,TextBold20Regular,TextItalic20Regular,Copy20Regular,MoreHorizontal20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function More(){
 const {ref,isOverflowing}=useOverflowMenu();
 return isOverflowing?<ToolbarButton ref={ref} aria-label="More" icon={<MoreHorizontal20Regular/>}/>:null;
}
function Demo({vertical,start,dark,rtl,min}){
 const [swapped,set]=React.useState(false);
 window.swap=()=>set(v=>!v);
 return (
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:300}}>
 <Overflow minimumVisible={min} padding={10} overflowAxis={vertical?'vertical':'horizontal'} overflowDirection={start?'start':'end'}>
 <div id="strip" style={{position:'absolute',display:'flex',left:20,top:20,width:vertical?32:220,height:vertical?220:32,flexDirection:vertical?'column':'row',alignItems:'center'}}>
 <OverflowReorderObserver/>
 {(swapped?['Save','Delete','Italic','Bold','Copy']:['Save','Delete','Bold','Italic','Copy']).map((label,i)=>{
  const Icon=[Save20Regular,Delete20Regular,TextBold20Regular,TextItalic20Regular,Copy20Regular][swapped&&[2,3].includes(i)?5-i:i];
  return <React.Fragment key={label}>
  {label==="Bold"&&!swapped||label==="Italic"&&swapped?<OverflowDivider groupId="format"><div data-line="true" style={{width:vertical?20:24,height:vertical?24:20,flexShrink:0,position:'relative'}}>
   <div style={{position:'absolute',left:vertical?0:12,top:vertical?12:0,width:vertical?20:1,height:vertical?1:20,background:'var(--colorNeutralStroke2)'}}/>
  </div></OverflowDivider>:null}
  <OverflowItem id={label} groupId={i===2||i===3?'format':undefined} {...(i===0?{pinned:true}:{priority:i===4?2:1})}>
  <ToolbarButton aria-label={label} style={{flexShrink:0}} icon={<Icon/>}/>
  </OverflowItem></React.Fragment>;
 })}
 <More/>
 </div></Overflow></FluentProvider>);
}
window.show=o=>flushSync(()=>root.render(<Demo {...o}/>));
