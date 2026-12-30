import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,CardFooter,Field,FluentProvider,Input,RatingDisplay,TeachingPopoverHeader,
  webDarkTheme,webLightTheme} from '@fluentui/react-components'

const stack={display:'flex',flexDirection:'column',gap:16}
const stripe={display:'flex',alignItems:'center',gap:24}
const mark=<span aria-hidden="true" style={{display:'block',width:8,height:8,background:'currentColor'}}/>
function Samples(){
  const [rtl,reverse]=React.useState(false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{...stack,padding:20,boxSizing:'border-box',height:'100vh'}}>
    <div style={stripe}><Button onClick={()=>reverse(!rtl)}>Reverse</Button></div>
    <FluentProvider dir={rtl?'rtl':'ltr'} style={{...stripe,alignItems:'flex-start'}}>
      {[undefined,'ltr','rtl'].map((dir,i)=>
        <div key={i} data-group={i} dir={dir} style={{...stack,width:300}}>
          <CardFooter action={<Button>Save</Button>}><Button>Review</Button></CardFooter>
          <CardFooter action={<Button>Open</Button>}/>
          <TeachingPopoverHeader icon={mark} dismissButton={{'aria-label':'Dismiss'}}>Sharing</TeachingPopoverHeader>
          <Field label="Alias" validationMessage="Enter an alias"><Input/></Field>
          <Field label="Code" size="small" orientation="horizontal" validationState="warning" validationMessage="Check code"><Input/></Field>
          <Field label="Address" size="large" orientation="horizontal" validationState="success" validationMessage="Verified"><Input/></Field>
          <RatingDisplay size="small" value={1.5} count={37}/>
          <RatingDisplay value={2} count={1} color="brand"/>
          <RatingDisplay size="large" value={3.5} count={1256} color="marigold"/>
          <RatingDisplay size="extra-large" value={4.5}/>
          <RatingDisplay compact value={4.5} count={120}/>
        </div>)}
    </FluentProvider>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Samples/>)
