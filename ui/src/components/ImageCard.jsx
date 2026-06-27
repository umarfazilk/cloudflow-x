import React from "react";

export default function ImageCard({ title, image, aspect = "aspect-video", tag }) {
  return (
    <div className="flex flex-col gap-2">
      {(title || tag) && (
        <div className="flex items-center justify-between">
          {title && <p className="text-[0.8rem] font-medium text-ink-700">{title}</p>}
          {tag && (
            <span className="chip-info rounded px-2 py-0.5 text-[0.6rem] font-medium tracking-wide">{tag}</span>
          )}
        </div>
      )}
      <div className={`${aspect} overflow-hidden rounded-card border border-line bg-paper`}>
        <img
          src={image}
          alt={title}
          className="h-full w-full object-cover"
          onError={(e) => {
            e.target.style.display = "none";
            e.target.parentNode.style.background = "#f3f4f6";
          }}
        />
      </div>
    </div>
  );
}
