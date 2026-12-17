import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,Input,Select} from '@fluentui/react-components'
import {AddRegular} from '@fluentui/react-icons'

const {theme,dir,language,label,mode,size,appearance,icon,invalid,readOnly,affixes,empty}=window.fixture
const field={width:'100%'}
const record=event=>window.events.push([event.type,event.target.value])
window.events=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider dir={dir} lang={language} theme={theme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16,minHeight:240,boxSizing:'border-box'}}>
    <Button size={size} appearance={appearance} icon={icon?<AddRegular/>:undefined}
      onClick={()=>window.events.push('pressed')}>{label}</Button>
    <Input size={size} style={field} aria-label="Name" aria-invalid={invalid}
      contentBefore={affixes?'$':undefined} contentAfter={affixes?'USD':undefined}
      placeholder="Enter a name" readOnly={readOnly} defaultValue={empty?'':label} onChange={record}/>
    <Select size={size} style={field} aria-label="Mode" aria-invalid={invalid} onChange={record}>
      <option>{mode}</option><option>Manual</option>
    </Select>
  </FluentProvider>)
