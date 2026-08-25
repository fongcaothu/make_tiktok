import {Config} from '@remotion/cli/config';

// Vai element cua Remotion Elements ve bang WebGL (@remotion/effects). Chrome
// headless mac dinh khong cap duoc WebGL2 context, render se chet ngay o frame
// dau voi "Failed to acquire WebGL2 context". `angle` la backend Remotion
// khuyen dung cho truong hop nay.
//
// Day la thu DUY NHAT duoc dat o file config. Moi thu khac (codec, image
// format, pixel format, ghi de file) do scripts/render-manifest.mjs truyen
// thang tren dong lenh — de mot ban render khong phu thuoc vao viec file nay
// co mat hay khong.
Config.setChromiumOpenGlRenderer('angle');
