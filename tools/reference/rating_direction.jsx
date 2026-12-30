import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Rating, webLightTheme, webDarkTheme} from '@fluentui/react-components'

const stack={display:'flex',flexDirection:'column',gap:20}
function Page(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,boxSizing:'border-box',padding:20,height:'100vh'}}>
    <div style={{display:'flex'}}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={stack}>
      <Rating name="service" aria-label="Service" color="brand" step={0.5} defaultValue={2.5}/>
      <div dir="ltr"><Rating name="speed" aria-label="Speed" size="large" step={0.5} defaultValue={1.5}/></div>
      <div dir="rtl"><Rating name="quality" aria-label="Quality" size="medium" color="marigold" step={0.5} defaultValue={3.5}/></div>
      <Rating name="support" aria-label="Support" defaultValue={3}/>
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
