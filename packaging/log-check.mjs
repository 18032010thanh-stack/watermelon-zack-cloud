// Exempt only the exact informational GPU metadata line; genuine errors remain errors.
export function logProblems(text){
 return text.split(/\r?\n/).filter(line=>{
  if(/^GPU: .*\bSwiftShader\b.*<- software rendering: it works, but slowly\s*$/i.test(line))return false;
  return /\[pageerror\]|\[page\] error|shader|WebGL: INVALID|ERROR/i.test(line);
 });
}
