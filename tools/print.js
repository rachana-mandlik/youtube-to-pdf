async source => {
  mermaid.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',
    themeVariables:{fontFamily:'Arial',primaryColor:'#e1f4ef',primaryTextColor:'#143746',
      primaryBorderColor:'#50928f',lineColor:'#216969',xyChart:{plotColorPalette:'#127a78'}}})
  document.body.innerHTML=marked.parse(source,{gfm:true})
  let id=0
  for(const block of document.querySelectorAll('pre code.language-mermaid')){
    const {svg}=await mermaid.render('study'+id++,block.textContent.trim())
    const figure=document.createElement('figure')
    figure.innerHTML=svg
    block.parentNode.replaceWith(figure)
  }
  await document.fonts.ready
}
