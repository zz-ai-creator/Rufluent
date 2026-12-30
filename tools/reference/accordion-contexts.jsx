import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,AccordionProvider,AccordionItemProvider,AccordionItem,AccordionHeader,AccordionPanel} from '@fluentui/react-components'

function Page(){
  const [second,toggle]=React.useReducer(v=>!v,false)
  const [log,write]=React.useState('')
  const requestToggle=({value})=>write(v=>v+value)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Change mode</Button>
      <div id="container" style={{width:320,display:'flex',flexDirection:'column'}}>
        <AccordionProvider value={{openItems:second?['B']:['A'],collapsible:true,multiple:false,requestToggle}}>
          <AccordionItem value="A">
            <AccordionHeader>Work</AccordionHeader>
            <AccordionPanel><div className="detail">One pending upload</div></AccordionPanel>
          </AccordionItem>
          <AccordionItemProvider value={{value:'B',open:second,disabled:false}}>
            <AccordionHeader>Travel</AccordionHeader>
            <AccordionPanel><div className="detail">No upcoming trips</div></AccordionPanel>
          </AccordionItemProvider>
          <AccordionItemProvider value={{value:'C',open:false,disabled:true}}>
            <AccordionHeader>Archived</AccordionHeader>
          </AccordionItemProvider>
        </AccordionProvider>
      </div>
      <Button>After</Button>
      <span id="history">{'History '+log+'.'}</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
