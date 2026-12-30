import React from 'react'
import {createRoot} from 'react-dom/client'
import {Persona,FluentProvider,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const sizes=['extra-small','small','medium','large','extra-large','huge']
const badgeSizes=[6,10,10,10,12,16]
const variants=window.photo ? ['available','away','busy','offline','available'].map((status,j)=>({
  secondaryText:'Engineering',
  presence:{status}
})) : window.badges ? [
  ...['available','busy','away','do-not-disturb','offline'].map(status=>({
    presence:{status},primaryText:'Ada',secondaryText:'Engineer',tertiaryText:'London',quaternaryText:'Research'
  }))
] : [
  {},
  {secondaryText:'Engineering',tertiaryText:'London',quaternaryText:'Research'},
  {secondaryText:'Engineering',textPosition:'before',textAlignment:'center'},
  {secondaryText:'Engineering',textPosition:'below'},
  {presenceOnly:true,secondaryText:'Engineering'}
]
createRoot(document.body).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column'}}>
    {sizes.map((size,i)=><div key={size} style={{display:'flex'}}>
      {variants.map((props,j)=>{
        const label='Person '+(i*variants.length+j+1)
        const Cell=window.rtl||(window.photo&&j>=3)?FluentProvider:'div'
        return <Cell key={j} {...(Cell===FluentProvider?{dir:'rtl'}:{})} style={{width:220,height:128,display:'flex',alignItems:'flex-start',padding:8,boxSizing:'border-box'}}>
          <Persona name="Ada Lovelace" size={size} {...props}
            avatar={{'aria-label':label,image:window.photo&&j!==2?{src:window.photo}:undefined}}
            presence={window.photo&&(j===1||j===4)?{...props.presence,
              icon:<svg width={badgeSizes[i]} height={badgeSizes[i]} viewBox="0 0 16 16"><path fill="currentColor" d="M2 2H14V14H2Z"/></svg>
            }:props.presenceOnly?{status:'available','aria-label':label}:props.presence}/>
        </Cell>
      })}
    </div>)}
  </FluentProvider>)
