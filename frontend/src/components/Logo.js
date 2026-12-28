import React from "react";
import { T } from "@/context/LanguageContext";

const logoSrc = `${process.env.PUBLIC_URL || ""}/brand/nexodum-logo.png`;

export function LogoMark({ size = 40, className = "" }) {
  return <img src={logoSrc} width={size} height={size} alt="" className={`nx-logo-mark ${className}`}
    aria-hidden="true" data-testid="logo-mark" draggable={false} />;
}

export default function Logo({ variant = "header", withTagline = true, onClick }) {
  const size = variant === "masthead" ? 102 : variant === "footer" ? 64 : 44;
  return (
    <div className={`nx-brand nx-brand-${variant}`} onClick={onClick} data-testid="brand-logo">
      <LogoMark size={size} />
      <div className="nx-brand-type">
        <span className="nx-wordmark">NEX<span>O</span>DUM</span>
        <span className="nx-brand-news"><T>NOTICIAS</T></span>
        {withTagline && <span className="nx-brand-tagline"><T>Historias que nos conectan</T></span>}
      </div>
    </div>
  );
}
