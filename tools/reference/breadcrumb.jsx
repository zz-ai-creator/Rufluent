import React from 'react'
import {createRoot} from 'react-dom/client'
import {Breadcrumb,BreadcrumbItem,BreadcrumbDivider,BreadcrumbButton,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.activations=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16,minHeight:240,boxSizing:'border-box'}}>
    {['medium','small','large','rtl'].map((variant,i)=>
      <FluentProvider key={variant} dir={i===3?'rtl':'ltr'}>
      <Breadcrumb size={i===3?'medium':variant} aria-label={variant} dir={i===3?'rtl':'ltr'}>
        {['Home','Files','Draft'].map((label,j)=><React.Fragment key={label}>
          {j>0 && <BreadcrumbDivider/>}
          <BreadcrumbItem>
            <BreadcrumbButton aria-label={label+' '+i} current={j===2} onClick={()=>window.activations.push(label+' '+i)}>{label}</BreadcrumbButton>
          </BreadcrumbItem>
        </React.Fragment>)}
      </Breadcrumb></FluentProvider>)}
  </FluentProvider>)
