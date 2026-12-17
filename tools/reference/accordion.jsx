import React from 'react'
import {createRoot} from 'react-dom/client'
import {Accordion,AccordionItem,AccordionHeader,AccordionPanel,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.toggles=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',gap:16,padding:16,minHeight:360,boxSizing:'border-box'}}>
    {['primary','optional'].map((group,i)=>
      <Accordion key={group} multiple={window.multiple} collapsible={i===1} defaultOpenItems={window.multiple?[]:['first']}
        onToggle={(_,data)=>window.toggles.push([group,data.value,data.openItems])}>
        {['first','second','third'].map((value,n)=>
          <AccordionItem key={value} value={value} disabled={n===2}>
            <AccordionHeader button={{'aria-controls':group+'-'+value}} size={i===0?'medium':'small'} expandIconPosition={i===0?'start':'end'}>
              {['General','Advanced','Locked','Account','Display','Offline'][i*3+n]}
            </AccordionHeader>
            <AccordionPanel id={group+'-'+value}>{group+' '+value}</AccordionPanel>
          </AccordionItem>)}
      </Accordion>)}
  </FluentProvider>)
