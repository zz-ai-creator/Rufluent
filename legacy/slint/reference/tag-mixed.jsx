import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,TagGroup,Tag,InteractionTag,InteractionTagPrimary,InteractionTagSecondary} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
function Demo({rtl,deferred,selectable}){
 // In v9 the primary onClick overrides the group selection handler.
 // Only install the event recorder for the non-selectable fixture.
 const [items,set]=React.useState(['a','b','c','d','e','f','g']);
 window.updateTags=order=>set(Array.from(order));
 return <FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
 <TagGroup defaultSelectedValues={selectable?[]:undefined} onTagSelect={selectable?()=>{}:undefined} aria-label="Mixed" style={{position:'absolute',left:20,top:20,width:700}}
 onDismiss={(_,d)=>{events+='-'+d.value;if(!deferred)set(prev=>prev.filter(v=>v!==d.value))}}>
 {items.map(v=>{
   const split='cf'.includes(v);
   if('abdg'.includes(v)||/[A-Z]/.test(v))return <Tag key={v} value={v} data-part={v} dismissible={v!=='a'} disabled={v==='d'||/[A-Z]/.test(v)}>{v}</Tag>;
   return <InteractionTag key={v} value={v}>
     <InteractionTagPrimary data-part={v} hasSecondaryAction={split} {...(selectable?{}:{onClick:()=>{events+='+'+v}})}>{v}</InteractionTagPrimary>
     {split&&<InteractionTagSecondary data-part={v+'s'} aria-label={v==='f'?'移除':'Remove '+v}/>}
   </InteractionTag>
 })}
 </TagGroup></FluentProvider>
}
window.events='';
window.show=o=>root.render(<Demo {...o}/>);
