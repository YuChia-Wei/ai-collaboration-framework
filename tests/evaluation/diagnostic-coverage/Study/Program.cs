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
        case ["preflight", var subject, var condition, var agent, var destinationRoot]:
            return (await Preflight.Prepare(subject, condition, agent, destinationRoot)).Print();
        case ["verify", var root, var digest]:
            return Preflight.Verify(root, digest).Print();
        case ["simulate", var caseId, var group, var cli, var outputDir]:
            return await Simulation.Run(caseId, group, cli, outputDir);
        case ["simulate-from", var preflight, var hash, var freshDir]:
            return await Simulation.FromPreflight(preflight, hash, freshDir);
        case ["__fixture", var dialect, .. var flags]:
            return SimulatedCli.Run(dialect, flags);
        case ["isolation", var record]:
            var status = Data.Parse<Isolation>(File.ReadAllText(record)).Status();
            Console.WriteLine(status);
            if (status == "attested") Console.Error.WriteLine("Manual attestation only. Evidence has not been verified.");
            return 2;
        case ["score", var labels]:
            Console.Write(Data.Format(Data.Parse<Assessment>(File.ReadAllText(labels)).Score()));
            break;
        case ["capture", var output]:
            await Calibration.Capture(output);
            break;
        default:
            throw new ArgumentException("prepare <id> <arm> <new-dir> | check <id> <arm> <dir> | preflight <id> <arm> <cli> <new-run-dir> | verify <run-dir> <evidence-sha256> | simulate <id> <arm> <agy|claude> <new-dir> | simulate-from <run-dir> <evidence-sha256> <new-dir> | isolation <record.json> | score <labels.json> | capture <new-dir>");
    }
    return 0;
}
catch (Exception error)
{
    Console.Error.WriteLine(error.Message);
    return 1;
}
