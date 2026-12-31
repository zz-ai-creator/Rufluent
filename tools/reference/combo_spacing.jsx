import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Combobox,Dropdown,Listbox,OptionGroup,Option} from '@fluentui/react-components'

const custom={spacingHorizontalXXS:'5px',spacingHorizontalXS:'9px',spacingHorizontalSNudge:'11px',
  spacingHorizontalS:'14px',spacingHorizontalMNudge:'16px',spacingHorizontalM:'20px',
  spacingVerticalXS:'7px',spacingVerticalSNudge:'10px'}
function Column({Field,name,items,multiple=false}){
  return <div style={{display:'flex',flexDirection:'column',gap:12,width:296}}>
    {['small','medium','large'].map((size,i)=>
      <Field key={size} size={size} aria-label={name+'-'+size} value={items[i]}>
        <Option value={items[i]}>{items[i]}</Option>
      </Field>)}
    <Listbox aria-label={name+' choices'} multiselect={multiple} defaultSelectedOptions={['a']}>
      <OptionGroup label={name+' group'}>
        <Option value="a">{items[0]}</Option>
        <Option value="b">{items[1]}</Option>
      </OptionGroup>
      <OptionGroup label={'Other '+name}>
        <Option value="c" disabled>{items[2]}</Option>
      </OptionGroup>
    </Listbox>
  </div>
}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:16,boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <div style={{display:'flex',gap:24}}>
      <Column Field={Combobox} name="Color" items={['Amber','Blue','Coral']}/>
      <Column Field={Dropdown} name="City" items={['Bonn','Oslo','Paris']} multiple/>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
