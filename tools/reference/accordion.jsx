import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Accordion, AccordionItem, AccordionHeader, AccordionPanel, webLightTheme, webDarkTheme} from '@fluentui/react-components'

function Demo(){
  const [history, log] = React.useState('')
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:12,padding:16,height:480,boxSizing:'border-box'}}>
    {[['Account','Blocked','Files'],['News','Tasks'],['Daily','Weekly']].map((group,i)=>
      <Accordion key={i} multiple={i===1} collapsible={i!==0}
        defaultOpenItems={i===0?['Account','Files']:undefined} openItems={i===2?['Daily']:undefined}
        onToggle={(_,d)=>log(s=>s+d.value[0]+d.openItems.map(v=>v[0]).join('')+'|')}>
        {group.map((v,j)=><AccordionItem key={v} value={v} disabled={v==='Blocked'}>
          <AccordionHeader size={i===0?'small':i===1?'medium':j?'extra-large':'large'} expandIconPosition={i===1?'end':'start'}>{v}</AccordionHeader>
          <AccordionPanel>{v} details</AccordionPanel>
        </AccordionItem>)}
      </Accordion>)}
    <span id="history">History {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
