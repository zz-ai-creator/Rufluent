import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Rating,RatingDisplay} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.changes=[];
window.show=(dark,color,rtl=false)=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:256}}>
 {['small','medium','large','extra-large'].map((size,i)=>
 <React.Fragment key={i+'-'+color+'-'+dark}>
 <Rating size={size} color={color} defaultValue={3.5} step={0.5} aria-label="Score" style={{position:'absolute',left:16,top:16+i*60}} onChange={(_,d)=>changes.push(d.value)}/>
 <RatingDisplay size={size} color={color} value={3.7} count={1128} style={{position:'absolute',left:190,top:16+i*60}}/>
 <RatingDisplay size={size} color={color} value={4.2} count={16} compact style={{position:'absolute',left:460,top:16+i*60}}/>
 <Rating size={size} color={color} max={4} defaultValue={0} aria-label="Rank" style={{position:'absolute',left:620,top:16+i*60}} onChange={(_,d)=>changes.push(d.value)}/>
 </React.Fragment>)}
 </FluentProvider>);
show(false,'neutral');
