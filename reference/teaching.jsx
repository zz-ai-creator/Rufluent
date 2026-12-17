import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider, webLightTheme, webDarkTheme, Button, TeachingPopover, TeachingPopoverTrigger, TeachingPopoverSurface, TeachingPopoverHeader, TeachingPopoverBody, TeachingPopoverTitle, TeachingPopoverFooter} from '@fluentui/react-components';
window.show=({dark,brand,vertical,rtl,single})=>createRoot(document.querySelector('#root')).render(
<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{width:416,height:340}}>
<TeachingPopover defaultOpen={!!single} appearance={brand?'brand':undefined} positioning="below">
<TeachingPopoverTrigger><Button style={{position:'absolute',left:160,top:16,width:96}}>Explore</Button></TeachingPopoverTrigger>
<TeachingPopoverSurface style={{width:320}}>
<TeachingPopoverHeader icon={{}} dismissButton={{}}>Tip</TeachingPopoverHeader>
<TeachingPopoverBody><TeachingPopoverTitle>Organize your workspace</TeachingPopoverTitle>Pin the tools you use most.</TeachingPopoverBody>
<TeachingPopoverFooter footerLayout={vertical?'vertical':'horizontal'} primary="Got it" secondary={single?undefined:"Later"}/>
</TeachingPopoverSurface></TeachingPopover></FluentProvider>);
