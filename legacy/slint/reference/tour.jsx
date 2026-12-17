import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider, webLightTheme, webDarkTheme, teamsLightTheme, teamsDarkTheme, teamsLightV21Theme, teamsDarkV21Theme, teamsHighContrastTheme, Button, TeachingPopover, TeachingPopoverTrigger, TeachingPopoverSurface, TeachingPopoverHeader, TeachingPopoverBody, TeachingPopoverTitle, TeachingPopoverCarousel, TeachingPopoverCarouselFooter, TeachingPopoverCarouselCard, TeachingPopoverCarouselNav, TeachingPopoverCarouselNavButton, TeachingPopoverCarouselPageCount} from '@fluentui/react-components';
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme];
window.show=({scheme,dark,brand,offset,rtl,count,media,width=320})=>createRoot(document.querySelector('#root')).render(
<FluentProvider theme={themes[scheme]??(dark?webDarkTheme:webLightTheme)} dir={rtl?'rtl':'ltr'} style={{width:416,height:media?610:340}}>
<TeachingPopover appearance={brand?'brand':undefined} positioning="below">
<TeachingPopoverTrigger><Button style={{position:'absolute',left:160,top:16,width:96}}>Explore</Button></TeachingPopoverTrigger>
<TeachingPopoverSurface style={{width}}>
<TeachingPopoverHeader icon={{}} dismissButton={{}}>Tip</TeachingPopoverHeader>
<TeachingPopoverCarousel defaultValue="Workspace" onValueChange={(_,d)=>window.current=d.value} onFinish={(_,d)=>window.finished=d}>
{['Workspace','Shortcuts','Sharing'].map((name,i)=><TeachingPopoverCarouselCard key={name} value={name}>
<TeachingPopoverBody mediaLength={['short','medium','tall'][i]} media={media?<img alt={name} src={media[i]} style={{width:'100%',height:'100%',objectFit:'cover'}}/>:undefined}><TeachingPopoverTitle>{name}</TeachingPopoverTitle>{['Pin the tools you use most.','Use keys to switch tools.','Invite your team.'][i]}</TeachingPopoverBody>
</TeachingPopoverCarouselCard>)}
<TeachingPopoverCarouselFooter layout={offset?'offset':'centered'} previous="Back" next="Next" initialStepText="Skip" finalStepText="Done">
{count?<TeachingPopoverCarouselPageCount>{(i,n)=>i+' of '+n}</TeachingPopoverCarouselPageCount>:<TeachingPopoverCarouselNav>{name=><TeachingPopoverCarouselNavButton aria-label={name}/>}</TeachingPopoverCarouselNav>}
</TeachingPopoverCarouselFooter>
</TeachingPopoverCarousel>
</TeachingPopoverSurface></TeachingPopover></FluentProvider>);
