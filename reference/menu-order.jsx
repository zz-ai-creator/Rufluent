import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,MenuList,MenuItemCheckbox,MenuItemRadio,MenuItemSwitch} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.show=({id,rows,initial,controlled,keep=false})=>{
 if(!keep){window.events=[];window.invocations=[];}
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
 <MenuList key={id} {...(controlled?{checkedValues:initial}:{defaultCheckedValues:initial})}
 onCheckedValueChange={(_,d)=>events.push([d.name,d.checkedItems])}>
 {rows.map(({kind,name,id,disabled})=>{
  const Item=kind==='radio'?MenuItemRadio:kind==='toggle'?MenuItemSwitch:MenuItemCheckbox;
  return <Item key={name+id} name={name} value={id} disabled={disabled} onClick={()=>window.invocations.push(id)}>{id}</Item>
 })}
 </MenuList></FluentProvider>));
};
window.step=i=>{
 const all=[...document.querySelectorAll('[aria-checked]')];
 flushSync(()=>all[i].click());
 return {i,events,checked:all.map(el=>el.getAttribute('aria-checked')==='true')};
};
