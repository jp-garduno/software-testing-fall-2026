// Renders JMeter's own "Aggregate Report" listener for a .jtl file into a PNG, without opening the GUI.
//
// Usage (from the homework folder):
//   java -cp "$JMETER_HOME/lib/*:$JMETER_HOME/lib/ext/*" scripts/AggregateReportShot.java \
//        "$JMETER_HOME" results/load_test_results.jtl screenshots/load_aggregate_report.png

import java.awt.Component;
import java.awt.Container;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.File;
import java.util.Locale;
import javax.imageio.ImageIO;
import javax.swing.JFrame;
import javax.swing.JScrollPane;
import javax.swing.JTable;
import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import org.apache.jmeter.reporters.ResultCollector;
import org.apache.jmeter.save.CSVSaveService;
import org.apache.jmeter.util.JMeterUtils;
import org.apache.jmeter.visualizers.StatVisualizer;
import org.apache.jmeter.visualizers.Visualizer;

public class AggregateReportShot {

    public static void main(String[] args) throws Exception {
        String home = args[0];
        String jtl = args[1];
        File png = new File(args[2]);

        JMeterUtils.setJMeterHome(home);
        JMeterUtils.loadJMeterProperties(home + "/bin/jmeter.properties");
        JMeterUtils.setLocale(Locale.ENGLISH);
        Locale.setDefault(Locale.ENGLISH);
        UIManager.setLookAndFeel(UIManager.getCrossPlatformLookAndFeelClassName());

        StatVisualizer visualizer = new StatVisualizer();
        ResultCollector collector = new ResultCollector();
        CSVSaveService.processSamples(jtl, (Visualizer) visualizer, collector);

        JFrame frame = new JFrame();
        SwingUtilities.invokeAndWait(() -> {
            frame.setContentPane(visualizer);
            frame.pack();
            frame.setSize(1500, 420);
            frame.validate();
        });
        // The visualizer refreshes its table with a Swing timer; give it time to catch up.
        Thread.sleep(2500);

        SwingUtilities.invokeAndWait(() -> {
            JTable table = findTable(visualizer);
            Container content = frame.getContentPane();
            int rows = table == null ? 10 : table.getRowCount();
            int height = 200 + (rows + 1) * (table == null ? 18 : table.getRowHeight());
            content.setSize(1500, height);
            layout(content);
            BufferedImage image = new BufferedImage(1500, height, BufferedImage.TYPE_INT_RGB);
            Graphics2D graphics = image.createGraphics();
            content.printAll(graphics);
            graphics.dispose();
            try {
                ImageIO.write(image, "png", png);
            } catch (java.io.IOException e) {
                throw new java.io.UncheckedIOException(e);
            }
        });
        System.exit(0);
    }

    private static void layout(Component component) {
        component.doLayout();
        if (component instanceof Container container) {
            for (Component child : container.getComponents()) {
                layout(child);
            }
        }
    }

    private static JTable findTable(Component component) {
        if (component instanceof JScrollPane pane && pane.getViewport().getView() instanceof JTable table) {
            return table;
        }
        if (component instanceof Container container) {
            for (Component child : container.getComponents()) {
                JTable found = findTable(child);
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }
}
