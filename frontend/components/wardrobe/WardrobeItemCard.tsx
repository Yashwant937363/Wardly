import { WardrobeItemResponse } from "@/src/types/wardrobe-item";
import { Card } from "../ui/card";
import { Palette, Shirt, Tag } from "lucide-react";
import { Badge } from "../ui/badge";

export default function WardrobeItemCard({
  item,
}: {
  item: WardrobeItemResponse;
}) {
  const dominantColors = item.colors?.dominant || [];
  return (
    <Card
      key={item.id}
      className="group border border-border/80 bg-card hover:border-primary/40 hover:shadow-lg transition-all duration-200 rounded-3xl overflow-hidden flex flex-col p-0"
    >
      {/* Item Image Box */}
      <div className="relative aspect-4/3 w-full bg-muted/40 overflow-hidden">
        {item.image?.thumbnail_url || item.image?.original_url ? (
          /* eslint-disable-next-line @next/next/no-img-element */
          <img
            src={item.image.thumbnail_url || item.image.original_url}
            alt={item.name}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center text-muted-foreground gap-2">
            <Shirt className="w-10 h-10 stroke-1" />
            <span className="text-xs font-medium">No Image</span>
          </div>
        )}

        {/* Top Badges overlay */}
        <div className="absolute top-3 left-3 flex flex-wrap gap-1.5 max-w-[80%]">
          {item.subType && (
            <Badge
              variant="secondary"
              className="bg-background/90 backdrop-blur-xs text-foreground font-semibold shadow-xs"
            >
              {item.subType}
            </Badge>
          )}
          {item.category && (
            <Badge
              variant="outline"
              className="bg-background/80 backdrop-blur-xs text-muted-foreground text-[10px]"
            >
              {item.category}
            </Badge>
          )}
        </div>
      </div>

      {/* Card Details */}
      <div className="p-5 flex flex-col flex-1 justify-between gap-4">
        <div className="space-y-2">
          <h3 className="font-heading font-bold text-base text-foreground leading-snug group-hover:text-primary transition-colors">
            {item.name}
          </h3>

          {/* Material & Primary Colors */}
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs text-muted-foreground">
            {item.material && (
              <span className="flex items-center gap-1">
                <Tag className="w-3 h-3 text-primary" />
                {item.material}
              </span>
            )}
            {item.colors?.primary_color_family && (
              <span className="flex items-center gap-1">
                <Palette className="w-3 h-3 text-primary" />
                {item.colors.primary_color_family}
              </span>
            )}
          </div>
        </div>

        {/* Dominant Color Swatches */}
        {dominantColors.length > 0 && (
          <div className="space-y-1.5 pt-2 border-t border-border/40">
            <span className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider block">
              Dominant Colors
            </span>
            <div className="flex items-center gap-2">
              {dominantColors.map((color, cIdx) => (
                <div
                  key={cIdx}
                  className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-muted/60 border border-border/40 text-[11px] font-medium"
                  title={`${color.name}: ${color.percentage}%`}
                >
                  <span
                    className="w-2.5 h-2.5 rounded-full border border-black/10 shrink-0"
                    style={{
                      backgroundColor: `rgb(${color.rgb.join(",")})`,
                    }}
                  />
                  <span>{color.name}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Season & Occasion Tags */}
        <div className="flex flex-wrap items-center gap-1 pt-1">
          {item.season?.map((s) => (
            <span
              key={s}
              className="px-2 py-0.5 rounded-md bg-primary/10 text-primary text-[10px] font-semibold"
            >
              {s}
            </span>
          ))}
          {item.occasion?.map((o) => (
            <span
              key={o}
              className="px-2 py-0.5 rounded-md bg-muted text-muted-foreground text-[10px] font-medium"
            >
              {o}
            </span>
          ))}
        </div>

        {/* Metadata Chips if available */}
        {item.metadata && Object.keys(item.metadata).length > 0 && (
          <div className="pt-2 border-t border-border/30 flex flex-wrap gap-x-2 gap-y-1 text-[11px] text-muted-foreground">
            {Object.entries(item.metadata).map(([k, v]) => (
              <span key={k} className="inline-flex items-center gap-1">
                <span className="capitalize font-medium text-foreground/80">
                  {k}:
                </span>
                <span>{String(v)}</span>
              </span>
            ))}
          </div>
        )}
      </div>
    </Card>
  );
}
