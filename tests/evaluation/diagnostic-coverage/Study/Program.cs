using DiagnosticCoverage;

try
{
    switch (args)
    {
        case ["prepare", var id, var arm, var destination]:
            Data.Export(destination, Case.Packet(id, arm));
            PacketCheck.Verify(id, arm, destination);
            break;
        case ["check", var checkId, var checkArm, var directory]:
            PacketCheck.Verify(checkId, checkArm, directory);
            Console.WriteLine("Packet matches. Agent environment unverified.");
            break;
        case ["isolation", var record]:
            var status = Data.Parse<Isolation>(File.ReadAllText(record)).Status();
            Console.WriteLine(status);
            return status == "attested" ? 0 : 2;
        case ["score", var labels]:
            Console.Write(Data.Format(Data.Parse<Assessment>(File.ReadAllText(labels)).Score()));
            break;
        case ["capture", var output]:
            await Calibration.Capture(output);
            break;
        default:
            throw new ArgumentException("prepare <id> <arm> <new-dir> | check <id> <arm> <dir> | isolation <record.json> | score <labels.json> | capture <new-dir>");
    }
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine(error.Message);
    return 1;
}
