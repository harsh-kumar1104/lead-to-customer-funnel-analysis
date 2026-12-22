// Three queries. Create one blank query for each and paste the block between the lines.
// Change Folder to the full path of data/processed/ on your computer.

// ---------------------------------------------------------------- query name: lead_funnel
let
    Folder   = "C:\lead-to-customer-funnel-analysis\data\processed\",
    Source   = Csv.Document(Binary.Decompress(File.Contents(Folder & "lead_funnel.csv.gz"), Compression.GZip), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"created_ts", type datetime}, {"created_month", type date}, {"hour_ist", Int64.Type}, {"dow_ist", Int64.Type}, {"hour_local", Int64.Type},
                   {"advisors_on_duty", Int64.Type}, {"attempts", Int64.Type}, {"response_min", type number},
                   {"is_contacted", Int64.Type}, {"is_connected", Int64.Type}, {"is_booked", Int64.Type}, {"is_attended", Int64.Type}, {"is_paid", Int64.Type},
                   {"gross_usd", type number}, {"net_usd", type number}, {"lessons", type number}}, "en-US"),
    WithDate = Table.AddColumn(Typed, "created_date", each DateTime.Date([created_ts]), type date)
in
    WithDate

// ---------------------------------------------------------------- query name: trial_detail
let
    Folder   = "C:\lead-to-customer-funnel-analysis\data\processed\",
    Source   = Csv.Document(Binary.Decompress(File.Contents(Folder & "trial_detail.csv.gz"), Compression.GZip), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"trial_sequence", Int64.Type}, {"trial_rating", type number}, {"is_supertutor", Int64.Type}, {"hourly_rate_usd", type number}, {"lag_hours", type number},
                   {"allotment_hours", type number}, {"reminder_sent", Int64.Type}, {"link_sent", Int64.Type}, {"link_delay_hours", type number}, {"is_paid", Int64.Type}, {"gross_usd", type number}}, "en-US")
in
    Typed

// ---------------------------------------------------------------- query name: advisor_roster
let
    Folder   = "C:\lead-to-customer-funnel-analysis\data\processed\",
    Source   = Csv.Document(File.Contents(Folder & "advisor_roster.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {{"roster_date_ist", type date}}, "en-US")
in
    Typed
