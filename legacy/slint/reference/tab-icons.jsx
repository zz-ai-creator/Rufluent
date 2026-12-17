import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,Tab,TabList} from '@fluentui/react-components';
import {Home20Regular,Home20Filled,Save20Regular,Save20Filled,Edit20Regular,Edit20Filled,Eye20Regular,Eye20Filled} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
function Demo({dark,rtl,size,vertical,auto}){
 const [value,set]=React.useState('Home');
 return <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:320}}>
 {['transparent','subtle','subtle-circular','filled-circular'].map((appearance,i)=>
 <TabList key={appearance} size={size} vertical={vertical} appearance={appearance} aria-label={appearance}
 style={{position:'absolute',left:vertical?24+i*145:24,top:vertical?24:24+i*72,width:vertical?128:552}}
 selectedValue={value} selectTabOnFocus={auto} onTabSelect={(_,d)=>{events.push(d.value);set(d.value)}}>
 {[['Home',Home20Regular,Home20Filled],['Files',Save20Regular,Save20Filled],['Edit',Edit20Regular,Edit20Filled],['View',Eye20Regular,Eye20Filled]].map(([v,Regular,Filled])=>
 <Tab key={v} value={v} aria-label={v} disabled={v==='Files'} icon={value===v?<Filled/>:<Regular/>}/>)}
 </TabList>)}</FluentProvider>;
}
window.show=o=>{
 window.events=[];flushSync(()=>root.render(<Demo {...o}/>));
 return [...document.querySelectorAll('[role=tab]')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel,x,y,width,height];
 });
};
