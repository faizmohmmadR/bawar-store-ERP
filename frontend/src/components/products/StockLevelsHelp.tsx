import { useLanguage } from '@/contexts/LanguageContext';

/** Plain-language help after the product form — stock alerts + flags + Var wt. */
export function StockLevelsHelp() {
  const { t } = useLanguage();

  return (
    <div className="space-y-3">
      <div className="rounded-xl border border-border/70 bg-muted/30 px-4 py-3 text-sm leading-relaxed text-muted-foreground">
        <p className="mb-2 font-medium text-foreground">
          {t('products.stockLevelsHelpTitle', 'What are Reorder level and Min stock?')}
        </p>
        <ul className="list-disc space-y-1.5 ps-5">
          <li>
            {t(
              'products.stockLevelsHelpReorder',
              'Reorder level = yellow warning. Stock is getting low — order soon. Example: rice Reorder = 50 kg.',
            )}
          </li>
          <li>
            {t(
              'products.stockLevelsHelpMin',
              'Min stock = red warning. Almost empty — urgent. Example: rice Min stock = 10 kg.',
            )}
          </li>
          <li>
            {t(
              'products.stockLevelsHelpRule',
              'Reorder should be higher than (or equal to) Min stock. Use 0 to turn either alert off. If you want only one alert, set Reorder and leave Min stock = 0.',
            )}
          </li>
        </ul>
      </div>

      <div className="rounded-xl border border-border/70 bg-muted/30 px-4 py-3 text-sm leading-relaxed text-muted-foreground">
        <p className="mb-2 font-medium text-foreground">
          {t('products.flagsHelpTitle', 'How to use Track expiry, Track batch, and Var wt')}
        </p>
        <ul className="list-disc space-y-1.5 ps-5">
          <li>
            {t(
              'products.flagsHelpExpiry',
              'Track expiry: turn ON for food/medicine that expires. On purchase you must enter Expiry date. Sales use older lots first (FEFO). See Stock → Expiring stock.',
            )}
          </li>
          <li>
            {t(
              'products.flagsHelpBatch',
              'Track batch / lot: turn ON only if you need supplier batch codes. For a normal supermarket, leave OFF — the system still tracks expiry lots automatically when Track expiry is on.',
            )}
          </li>
          <li>
            {t(
              'products.flagsHelpVarWt',
              'Var wt (on a unit row): turn ON when that unit is sold/bought by real weight, not a fixed size. Example: cheese “piece” may be 0.87 kg or 1.12 kg — you enter the actual kg on the purchase/sale line. Leave OFF for fixed packs (1 carton = 12 bottles).',
            )}
          </li>
        </ul>
      </div>
    </div>
  );
}
