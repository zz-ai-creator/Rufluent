import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,TagPicker,TagPickerControl,TagPickerGroup,TagPickerInput,TagPickerButton,TagPickerList,TagPickerOption,TagPickerOptionGroup,Tag} from '@fluentui/react-components';
import {Folder20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
const options=['Design','Motion','Studio','Archive'];
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Demo({id,preview,scheme,multilingual,dark,rtl,button,size,top=24,left=36,long,width=344,initial=[]}){
 const [selected,set]=React.useState(initial);
 const input={'aria-label':'Projects',placeholder:'Choose projects'};
 function row(i){return <TagPickerOption key={i} value={options[i]} disabled={i===2} media={i===1?<Folder20Regular/>:undefined} secondaryContent={i===1?'Animation':undefined}>{options[i]}</TagPickerOption>}
 return <FluentProvider dir={rtl?'rtl':'ltr'} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:340}}>
 <div data-test-case={id} style={{position:'absolute',left,top,width}}>
 <TagPicker defaultOpen={preview} size={size} selectedOptions={selected} onOptionSelect={(_,d)=>set(d.selectedOptions)}>
 <TagPickerControl>
 <TagPickerGroup aria-label="Selected projects">{selected.map(t=><Tag key={t} value={t}>{t}</Tag>)}</TagPickerGroup>
 {button?<TagPickerButton {...input}/>:<TagPickerInput {...input}/>}
 </TagPickerControl>
 <TagPickerList>
 {multilingual?<TagPickerOptionGroup label="Projects">{["Design", "Motion", "Studio", "Archive", "Équipe", "Écran", "設計", "制作", "アニメ", "자료", "Δοκιμή", "Проект", "مرحبا", "文件"].map(t=><TagPickerOption key={t} value={t}>{t}</TagPickerOption>)}</TagPickerOptionGroup>:<>
 <TagPickerOptionGroup label="Current">{[0,1,2].map(row)}</TagPickerOptionGroup>
 <TagPickerOptionGroup label="Other">{row(3)}
 {long&&Array.from({length:16},(_,i)=><TagPickerOption value={'Item '+i} key={i}>{'Item '+i}</TagPickerOption>)}
 </TagPickerOptionGroup>
 </>}
 </TagPickerList>
 </TagPicker></div></FluentProvider>
}
window.show=o=>root.render(<Demo key={o.id} {...o}/>);
