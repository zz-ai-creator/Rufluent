import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Card, CardPreview, FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const stack = {display:'flex', flexDirection:'column', gap:16}
const logo = <div style={{width:32,height:32,background:'#ffb900'}}/>
const cover = <div style={{height:88,background:'#005a9e'}}/>
const landscape = <div style={{height:72,background:'#038387'}}/>

function Column(){
  return <div data-column="" style={{...stack,width:280}}>
    <Card aria-label="Project" floatingAction={<Button>Pin</Button>}>
      <CardPreview logo={logo}>{cover}</CardPreview>
      <div>Project</div>
    </Card>
    <Card aria-label="Review" orientation="horizontal" size="small" appearance="outline">
      <CardPreview style={{width:96}} logo={logo}>{landscape}</CardPreview>
      <div>Review</div>
    </Card>
    <Card aria-label="Plan" size="large" appearance="filled-alternative">
      <div>Plan</div>
      <CardPreview logo={logo}>{landscape}</CardPreview>
    </Card>
    <Card aria-label="Map" size="small" floatingAction={<Button>View</Button>}>
      <CardPreview logo={logo}>{cover}</CardPreview>
    </Card>
  </div>
}

function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,boxSizing:'border-box',padding:20,height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{display:'flex',gap:24,alignItems:'flex-start'}}>
      <Column/>
      <div dir="ltr"><Column/></div>
      <div dir="rtl"><Column/></div>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.querySelector('#app')).render(<Samples/>)
