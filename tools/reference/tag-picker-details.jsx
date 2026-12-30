import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar,FluentProvider,TagPicker,TagPickerButton,TagPickerControl,TagPickerGroup,
  TagPickerList,TagPickerOption,webDarkTheme,webLightTheme} from '@fluentui/react-components'

function Directory({dir,name}){
  const [request,record]=React.useState('None')
  return <FluentProvider dir={dir} style={{width:320}}>
    <TagPicker selectedOptions={[]} onOptionSelect={(_,data)=>record(data.value)}>
      <TagPickerControl>
        <TagPickerGroup aria-label={name+' tags'}/>
        <TagPickerButton aria-label={name} placeholder="Choose people"/>
      </TagPickerControl>
      <TagPickerList>
        <TagPickerOption value="Ada" text="Ada Lovelace"
            media={<Avatar name="Ada Lovelace" size={32} aria-hidden="true"/>}
            secondaryContent="Research"><span className="title">Ada Lovelace</span></TagPickerOption>
        <TagPickerOption value="Ben" text="Ben Stone"
            media={<Avatar name="Ben Stone" size={24} aria-hidden="true"/>}>
          <span className="title">Ben Stone</span>
        </TagPickerOption>
        <TagPickerOption value="Studio" text="Studio"
            secondaryContent="Design team"><span className="title">Studio</span></TagPickerOption>
        <TagPickerOption value="Cleo" text="Cleo Yang" disabled
            media={<Avatar name="Cleo Yang" size={40} aria-hidden="true"/>}
            secondaryContent="Away"><span className="title">Cleo Yang</span></TagPickerOption>
        <TagPickerOption value="Alex" text="Alex Morgan, international project coordinator"
            media={<Avatar name="Alex Morgan" size={32} aria-hidden="true"/>}
            secondaryContent="Product design and research across North America and Europe">
          <span className="title">Alex Morgan, international project coordinator</span>
        </TagPickerOption>
        <TagPickerOption value="Guest" text="Guest"><span className="title">Guest</span></TagPickerOption>
      </TagPickerList>
    </TagPicker>
    <div className="log" style={{marginTop:360}}>Requested {request}</div>
  </FluentProvider>
}

function Page(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
      style={{display:'flex',alignItems:'flex-start',gap:40,padding:24,height:'100vh',boxSizing:'border-box'}}>
    <Directory name="People" dir="ltr"/>
    <Directory name="People RTL" dir="rtl"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
