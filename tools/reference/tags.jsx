import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Tag,TagGroup,
  InteractionTag,InteractionTagPrimary,InteractionTagSecondary} from '@fluentui/react-components'

function App(){
  const [history,add]=React.useReducer((s,key)=>s+key,'')
  const dismiss=(_,d)=>add('-'+d.value)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16,height:320,boxSizing:'border-box'}}>
      <TagGroup aria-label="Topics">
        <Tag>Work</Tag><Tag shape="circular" appearance="outline">Ideas</Tag>
        <Tag secondaryText="Editor">Ada</Tag><Tag disabled>Locked</Tag>
      </TagGroup>
      <TagGroup aria-label="Review" dismissible onDismiss={dismiss}>
        <Tag value="A">Alpha</Tag><Tag value="B" disabled>Beta</Tag>
        <Tag value="C" appearance="outline" shape="circular">City</Tag>
        <Tag value="D" appearance="brand">Done</Tag>
      </TagGroup>
      <TagGroup aria-label="People" onTagSelect={(_,d)=>add('+'+d.value)} onDismiss={dismiss}>
        <InteractionTag value="E">
          <InteractionTagPrimary hasSecondaryAction>Emma</InteractionTagPrimary>
          <InteractionTagSecondary aria-label="Remove"/>
        </InteractionTag>
        <InteractionTag appearance="outline" shape="circular" value="F">
          <InteractionTagPrimary hasSecondaryAction>Finn</InteractionTagPrimary>
          <InteractionTagSecondary aria-label="Remove"/>
        </InteractionTag>
        <InteractionTag value="G" disabled><InteractionTagPrimary>Guest</InteractionTagPrimary></InteractionTag>
      </TagGroup>
      <TagGroup aria-label="Small" dismissible size="small" appearance="outline" onDismiss={dismiss}>
        <Tag value="H">High</Tag><Tag value="I" shape="circular">Inbox</Tag>
        <Tag dismissible={false}>Text</Tag>
      </TagGroup>
      <TagGroup aria-label="Compact" dismissible size="extra-small" onDismiss={dismiss}>
        <Tag value="J">June</Tag><Tag shape="circular" value="K">July</Tag>
      </TagGroup>
      <div id="log">History {history}.</div>
    </div>
  </FluentProvider>
}
function Compact(){
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16}}>
      {['Emma','Finn'].map((name,i)=>{
        const size=i?'extra-small':'small'
        return <TagGroup key={name} size={size} aria-label={size}>
          <InteractionTag value={name}>
            <InteractionTagPrimary hasSecondaryAction>{name}</InteractionTagPrimary>
            <InteractionTagSecondary aria-label="Remove"/>
          </InteractionTag>
        </TagGroup>
      })}
    </div>
  </FluentProvider>
}
function Controlled(){
  const [history,record]=React.useReducer((s,k)=>s+k,'')
  const select=(_,data)=>record(data.value)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16}}>
      <TagGroup aria-label="Local" defaultSelectedValues={['A']} onTagSelect={select}>
        <InteractionTag value="A"><InteractionTagPrimary>Apple</InteractionTagPrimary></InteractionTag>
        <InteractionTag value="B"><InteractionTagPrimary>Berry</InteractionTagPrimary></InteractionTag>
      </TagGroup>
      <TagGroup aria-label="Controlled" selectedValues={['C']} onTagSelect={select}>
        <InteractionTag value="C"><InteractionTagPrimary>Cherry</InteractionTagPrimary></InteractionTag>
        <InteractionTag value="D"><InteractionTagPrimary>Date</InteractionTagPrimary></InteractionTag>
      </TagGroup>
      <div id="log">History {history}.</div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(window.controlled?<Controlled/>:window.compact?<Compact/>:<App/>)
