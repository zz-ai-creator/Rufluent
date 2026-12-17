import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,FlatTree,FlatTreeItem,TreeItemLayout,Button} from '@fluentui/react-components';
import {Edit20Regular,Delete20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
window.events=[];
window.visibility=[];
window.show=({rtl,small,mode,dark,capture,visibility,actions=[{label:"Edit"},{label:"Delete"}]})=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:capture?180:undefined}} dir={rtl?'rtl':'ltr'}>
  <FlatTree navigationMode={mode} size={small?'small':'medium'} aria-label="Files"
   style={{position:'absolute',left:20,top:20,width:340}}>
   {['Alpha','Beta'].map((name,i)=><FlatTreeItem key={name} value={name} data-row={i}
    itemType="leaf" aria-level={1} aria-posinset={i+1} aria-setsize={2}
    onClick={e=>{if(!e.target.closest('button'))events.push(name)}}>
    <TreeItemLayout aside="v2" actions={{visible:visibility?.[i],onVisibilityChange:(_,d)=>window.visibility.push([name,d.visible]),children:<>
     {actions.map(({label,disabled,focusable})=><Button key={label} aria-label={label}
       disabled={disabled} disabledFocusable={focusable} appearance="subtle" size="small"
       icon={label==='Delete'?<Delete20Regular/>:<Edit20Regular/>}
       onClick={()=>events.push(name+label)}/>)}
    </>}}>{name}</TreeItemLayout>
   </FlatTreeItem>)}
  </FlatTree>
 </FluentProvider>);
