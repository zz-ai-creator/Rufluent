import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Avatar,AvatarGroup,AvatarGroupItem,AvatarGroupPopover,partitionAvatarGroupItems} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
const sizes=[16,20,24,28,32,36,40,48,56,64,72,96,120,128];
const names=['Ada Lovelace','Grace Hopper','Alan Turing','Katherine Johnson'];
window.show=(dark=false,shape='circular',active='unset',overflow=false,rtl=false)=>{
const {inlineItems,overflowItems}=partitionAvatarGroupItems({items:names,maxInlineItems:overflow?3:5});
root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:830}}>
 {[0,1,2,3].map(j=>sizes.map((size,i)=>
 <Avatar key={i+'-'+j} size={size} shape={shape} name={['Ada Lovelace','Grace Hopper','林青','Alan Turing'][j]}
 color={['neutral','brand','neutral','colorful'][j]} active={active}
 badge={j===1?{status:'available'}:undefined} style={{position:'absolute',left:20+sizes.slice(0,i).reduce((a,b)=>a+b+20,0),top:20+j*166}}/>))}
 {['stack','spread'].map((layout,j)=>[16,24,32,48,64].map((size,i)=>
 <AvatarGroup layout={layout} size={size} key={i+'-'+j} style={{position:'absolute',left:[20,132,290,482,750][i],top:682+j*74}}>
 {inlineItems.map(name=><AvatarGroupItem key={name} name={name} color="colorful"/>)}
 {overflowItems&&<AvatarGroupPopover>{overflowItems.map(name=><AvatarGroupItem key={name} name={name} color="colorful"/>)}</AvatarGroupPopover>}
 </AvatarGroup>))}
 </FluentProvider>);}
show();
