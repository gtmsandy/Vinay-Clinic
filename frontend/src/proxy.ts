import createIntlMiddleware from "next-intl/middleware";
import { NextResponse, type NextRequest } from "next/server";
import { routing } from "./i18n/routing";

const handleI18n = createIntlMiddleware(routing);

export default function proxy(req: NextRequest) {
  const pathname = req.nextUrl.pathname;
  if (/\/(patient|doctor)(\/|$)/.test(pathname) && !req.cookies.has("vinay_session")) {
    return NextResponse.redirect(new URL(pathname.includes("/doctor") ? "/en/doctor-login" : "/en/patient-login", req.url));
  }
  return handleI18n(req);
}

export const config = { matcher: ["/((?!_next|.*\\..*).*)"] };
